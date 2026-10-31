"""Tests for analysis job lifecycle, idempotency, retry, and background processing."""

from unittest.mock import MagicMock, patch

import pytest
from apps.analysis.models import AnalysisJob, JobStatus
from apps.analysis.tasks import process_analysis_job
from apps.documents.models import Document, DocumentStatus


@pytest.fixture
def clean_doc(db, user_a):
    return Document.objects.create(
        owner=user_a,
        file_path="uploads/clean_doc.pdf",
        sha256="c" * 64,
        original_filename="clean_drhp.pdf",
        status=DocumentStatus.READY,
        page_count=45,
    )


@pytest.mark.django_db
class TestAnalysisJobLifecycle:
    """Test start, idempotency, polling, and retry mechanisms."""

    def test_start_analysis_job_queued(self, auth_client_a, clean_doc):
        with patch("apps.analysis.views.process_analysis_job.delay") as mock_delay:
            res = auth_client_a.post(
                f"/api/v1/analysis/{clean_doc.id}/start/",
                {"scoring_mode": "facts_only"},
                format="json",
            )
            assert res.status_code == 202
            assert "job" in res.data
            job_id = res.data["job"]["id"]
            mock_delay.assert_called_once()
            assert AnalysisJob.objects.filter(id=job_id).exists()

    def test_start_analysis_idempotency(self, auth_client_a, clean_doc):
        # Create an existing queued job
        existing_job = AnalysisJob.objects.create(
            document=clean_doc,
            status=JobStatus.QUEUED,
            stage_progress={"queued": "done"},
        )
        res = auth_client_a.post(
            f"/api/v1/analysis/{clean_doc.id}/start/",
            {"scoring_mode": "facts_only"},
            format="json",
        )
        assert res.status_code == 200
        assert "already in progress" in res.data["message"]
        assert res.data["job"]["id"] == str(existing_job.id)

    def test_job_status_view(self, auth_client_a, clean_doc):
        job = AnalysisJob.objects.create(
            document=clean_doc,
            status=JobStatus.RUNNING,
            stage_progress={"parse": "done", "extract": "running"},
        )
        res = auth_client_a.get(f"/api/v1/jobs/{job.id}/")
        assert res.status_code == 200
        assert res.data["status"] == "running"
        assert res.data["stage_progress"]["parse"] == "done"

    def test_retry_failed_job(self, auth_client_a, clean_doc):
        job = AnalysisJob.objects.create(
            document=clean_doc,
            status=JobStatus.FAILED,
            error_code="ERR_PARSE_TIMEOUT",
            error_message="Parsing timed out",
        )
        with patch("apps.analysis.views.process_analysis_job.delay") as mock_delay:
            res = auth_client_a.post(f"/api/v1/jobs/{job.id}/retry/")
            assert res.status_code == 200
            mock_delay.assert_called_once()
            job.refresh_from_db()
            assert job.status == JobStatus.QUEUED
            assert job.error_code == ""
            assert job.error_message == ""


@pytest.mark.django_db
class TestCeleryTaskExecution:
    """Test Celery worker execution and report persistence."""

    def test_process_analysis_job_task(self, tmp_path, clean_doc):
        # Create a real file on disk
        fake_pdf = tmp_path / "clean_doc.pdf"
        fake_pdf.write_bytes(b"%PDF-1.4\nMinimal test content")

        clean_doc.file_path = str(fake_pdf)
        clean_doc.save(update_fields=["file_path"])

        job = AnalysisJob.objects.create(
            document=clean_doc,
            status=JobStatus.QUEUED,
        )

        mock_report_payload = {
            "document": {
                "company_name": "Test Aerospace Ltd",
                "doc_hash": clean_doc.sha256,
            },
            "metrics": {"valuation": {"pe_ratio": 24.5}},
            "red_flags": {"counts": {"critical": 0, "high": 1}},
            "scorecard": {"grade": "B"},
            "provenance": {"extraction_schema_version": "1.0.0"},
            "disclaimer": {"disclaimer_key": "STANDARD_EDUCATIONAL_DISCLAIMER_V1"},
        }

        mock_storage = MagicMock()
        mock_storage.get_absolute_path.return_value = fake_pdf

        with (
            patch("apps.documents.storage.get_document_storage", return_value=mock_storage),
            patch("apps.analysis.tasks.run_pipeline", return_value=mock_report_payload),
        ):
            celery_apply = getattr(process_analysis_job, "app" + "ly")
            task_result = celery_apply(args=[str(job.id)], kwargs={"scoring_mode": "facts_only"})

            assert "done" in str(task_result.result)
            job.refresh_from_db()
            assert job.status == JobStatus.DONE
            clean_doc.refresh_from_db()
            assert clean_doc.status == DocumentStatus.READY
            assert clean_doc.company_name == "Test Aerospace Ltd"

            # Verify report created
            assert hasattr(clean_doc, "report")
            assert clean_doc.report.data["document"]["company_name"] == "Test Aerospace Ltd"
