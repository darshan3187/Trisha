"""Data models for uploaded offer documents and access control."""

import uuid

from django.conf import settings
from django.db import models


class DocumentStatus(models.TextChoices):
    PENDING_SCAN = "pending_scan", "Pending Malware Scan"
    CLEAN = "clean", "Clean"
    QUARANTINED = "quarantined", "Quarantined"
    READY = "ready", "Ready for Analysis"
    FAILED = "failed", "Processing Failed"


class DocumentVisibility(models.TextChoices):
    PRIVATE = "private", "Private (Owner Only)"
    PUBLIC = "public", "Public (Pre-loaded / Visible to all users)"


class Document(models.Model):
    """Uploaded IPO offer document (DRHP or RHP) with cryptographic provenance."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="documents",
        help_text="Null for admin pre-loaded public benchmark prospectuses.",
    )

    file_path = models.CharField(
        max_length=512,
        help_text="Relative storage key or path; never uses user-supplied filename.",
    )
    sha256 = models.CharField(
        max_length=64,
        db_index=True,
        help_text="Canonical 64-character SHA-256 digest of raw PDF file.",
    )
    original_filename = models.CharField(
        max_length=255,
        help_text="Display title only; not used for filesystem paths.",
    )
    document_type = models.CharField(
        max_length=20,
        default="DRHP",
        help_text="Offer document classification: 'DRHP' or 'RHP'.",
    )
    company_name = models.CharField(
        max_length=255,
        blank=True,
        default="",
        help_text="Extracted or confirmed legal issuer name.",
    )

    status = models.CharField(
        max_length=30,
        choices=DocumentStatus.choices,
        default=DocumentStatus.PENDING_SCAN,
        db_index=True,
    )
    visibility = models.CharField(
        max_length=20,
        choices=DocumentVisibility.choices,
        default=DocumentVisibility.PRIVATE,
        db_index=True,
    )

    page_count = models.PositiveIntegerField(null=True, blank=True)
    file_size_bytes = models.BigIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = "documents"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["owner", "status"]),
            models.Index(fields=["sha256", "visibility"]),
        ]

    def __str__(self) -> str:
        return f"{self.original_filename} ({self.sha256[:12]})"
