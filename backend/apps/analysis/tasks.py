"""Celery background tasks for orchestrating pipeline stages with retry backoff and audit logging."""

import logging
import time
from pathlib import Path

from celery import shared_task
from django.conf import settings
from ipo_pipeline.run import run_pipeline

from .models import AnalysisJob, JobStatus, Report, UsageEvent

logger = logging.getLogger(__name__)


@shared_task(bind=True, queue="parse", max_retries=3, default_retry_delay=10)
def process_analysis_job(self, job_id: str, scoring_mode: str = "facts_only") -> str:
    """Execute end-to-end IPO analysis pipeline asynchronously.

    Updates AnalysisJob stage progress safely and registers the final Report.
    """
    try:
        job = AnalysisJob.objects.select_related("document").get(pk=job_id)
    except AnalysisJob.DoesNotExist:
        logger.error(f"AnalysisJob {job_id} not found.")
        return f"Job {job_id} not found"

    doc = job.document
    job.status = JobStatus.RUNNING
    job.save(update_fields=["status", "updated_at"])

    # Resolve local PDF path
    from apps.documents.storage import get_document_storage

    storage = get_document_storage()
    pdf_path = storage.get_absolute_path(doc.file_path)

    if not pdf_path.exists():
        job.status = JobStatus.FAILED
        job.error_code = "ERR_FILE_NOT_FOUND"
        job.error_message = "Prospectus PDF file not found in storage."
        job.save(update_fields=["status", "error_code", "error_message", "updated_at"])
        return f"File not found: {doc.file_path}"

    extracted_root = getattr(settings, "EXTRACTED_DATA_DIR", Path("data/extracted"))
    extracted_root.mkdir(parents=True, exist_ok=True)

    start_time = time.time()
    try:
        # Run orchestrator
        report_data = run_pipeline(
            pdf_path=pdf_path,
            data_dir=extracted_root,
            scoring_mode=scoring_mode,
            force=False,
        )

        elapsed = time.time() - start_time
        timings = job.timings or {}
        timings["total_pipeline_seconds"] = round(elapsed, 2)

        # Mark all stages done
        stages = [
            "parse",
            "extract",
            "validate",
            "metrics",
            "flags",
            "llm_review",
            "scorecard",
            "assemble",
        ]
        progress = dict.fromkeys(stages, "done")

        # Update document company name if extracted
        company_name = report_data.get("document", {}).get("company_name", "")
        if company_name and not doc.company_name:
            doc.company_name = company_name
            doc.save(update_fields=["company_name"])

        # Normalize report_data into clean JSON primitives (converts Decimal to string/number)
        import json

        clean_report_data = json.loads(json.dumps(report_data, default=str))

        # Persist report in PostgreSQL / SQLite
        report, _ = Report.objects.update_or_create(
            document=doc,
            defaults={
                "data": clean_report_data,
                "schema_version": clean_report_data.get("provenance", {}).get(
                    "extraction_schema_version", "1.0.0"
                ),
                "rules_version": clean_report_data.get("provenance", {}).get(
                    "scoring_rules_version", "1.0.0"
                ),
                "scoring_mode": scoring_mode,
                "disclaimer_key": clean_report_data.get("disclaimer", {}).get(
                    "disclaimer_key", "STANDARD_EDUCATIONAL_DISCLAIMER_V1"
                ),
            },
        )

        job.status = JobStatus.DONE
        job.stage_progress = progress
        job.timings = timings
        job.report_path = str(extracted_root / doc.sha256 / "report.json")
        job.pipeline_versions = report_data.get("provenance", {})
        job.save(
            update_fields=[
                "status",
                "stage_progress",
                "timings",
                "report_path",
                "pipeline_versions",
                "updated_at",
            ]
        )

        # Log usage audit event
        UsageEvent.objects.create(
            user=doc.owner,
            document=doc,
            event_type="full_pipeline_analysis",
            tokens_in=0,
            tokens_out=0,
        )

        doc.status = "ready"
        doc.save(update_fields=["status"])

        logger.info(f"AnalysisJob {job_id} completed successfully in {elapsed:.1f}s.")
        return f"Job {job_id} done"

    except Exception as exc:
        logger.exception(f"AnalysisJob {job_id} encountered unexpected failure: {exc}")
        job.status = JobStatus.FAILED
        job.error_code = "ERR_PIPELINE_EXECUTION"
        job.error_message = (
            "Pipeline processing failed during execution. Please retry or contact support."
        )
        job.save(update_fields=["status", "error_code", "error_message", "updated_at"])

        doc.status = "failed"
        doc.save(update_fields=["status"])

        # Bounded retry with exponential backoff if Celery not in eager mode
        if not getattr(settings, "CELERY_TASK_ALWAYS_EAGER", False):
            raise self.retry(exc=exc, countdown=2**self.request.retries * 5) from exc
        return f"Job {job_id} failed: {exc}"
