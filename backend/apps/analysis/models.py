"""Data models for background analysis jobs, reports, and spend audit events."""

import uuid
from decimal import Decimal

from django.conf import settings
from django.core.serializers.json import DjangoJSONEncoder
from django.db import models


class JobStatus(models.TextChoices):
    QUEUED = "queued", "Queued"
    RUNNING = "running", "Running"
    DONE = "done", "Done"
    FAILED = "failed", "Failed"
    CANCELLED = "cancelled", "Cancelled"


class AnalysisJob(models.Model):
    """Execution record for pipeline processing jobs and per-stage progress."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    document = models.ForeignKey(
        "documents.Document",
        on_delete=models.CASCADE,
        related_name="jobs",
        db_index=True,
    )
    status = models.CharField(
        max_length=20,
        choices=JobStatus.choices,
        default=JobStatus.QUEUED,
        db_index=True,
    )
    stage_progress = models.JSONField(
        default=dict,
        help_text="Status per stage: parse, extract, validate, metrics, flags, llm_review, scorecard, assemble",
    )
    timings = models.JSONField(
        default=dict,
        help_text="Per-stage latency seconds.",
    )
    error_code = models.CharField(
        max_length=50,
        blank=True,
        default="",
        help_text="Standardized error code (e.g. ERR_PARSE_CORRUPT, ERR_SCHEMA_INVALID).",
    )
    error_message = models.CharField(
        max_length=255,
        blank=True,
        default="",
        help_text="User-safe error explanation (no internal tracebacks).",
    )
    pipeline_versions = models.JSONField(
        default=dict,
        help_text="Versions of parser, extraction schema, rules, and model name.",
    )
    report_path = models.CharField(max_length=512, blank=True, default="")

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "analysis_jobs"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Job {self.id} for Doc {self.document.sha256[:10]} [{self.status}]"


class Report(models.Model):
    """Analyzed prospectus report storing structured report.json with version audit records."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    document = models.OneToOneField(
        "documents.Document",
        on_delete=models.CASCADE,
        related_name="report",
        db_index=True,
    )
    data = models.JSONField(
        encoder=DjangoJSONEncoder,
        help_text="Full structured report.json containing document metadata, validation, metrics, flags, and scorecard.",
    )
    schema_version = models.CharField(max_length=20, default="1.0.0")
    rules_version = models.CharField(max_length=20, default="1.0.0")
    scoring_mode = models.CharField(max_length=20, default="facts_only")
    disclaimer_key = models.CharField(max_length=100, default="STANDARD_EDUCATIONAL_DISCLAIMER_V1")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = "reports"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        company = self.data.get("document", {}).get("company_name", "Unknown")
        return f"Report for {company} (Doc {self.document.sha256[:10]})"


class UsageEvent(models.Model):
    """Spend and token audit event (no document or personal text)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="usage_events",
    )
    document = models.ForeignKey(
        "documents.Document",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="usage_events",
    )
    event_type = models.CharField(max_length=50, db_index=True)
    tokens_in = models.IntegerField(default=0)
    tokens_out = models.IntegerField(default=0)
    cost_usd = models.DecimalField(max_digits=10, decimal_places=5, default=Decimal("0.0"))
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = "analysis_usage_events"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.event_type} (${self.cost_usd})"
