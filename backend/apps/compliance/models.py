"""Data models for statutory consent logging and legal compliance tracking."""

import uuid

from django.conf import settings
from django.db import models


class ConsentDocumentType(models.TextChoices):
    TERMS = "terms", "Terms of Service"
    PRIVACY = "privacy", "Privacy Policy"
    DISCLAIMER = "disclaimer", "Statutory Investment Disclaimer"
    MARKETING = "marketing", "Marketing Communications"


class ConsentRecord(models.Model):
    """Immutable audit trail of user agreement to statutory terms, privacy, and disclaimers."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="consent_records",
        db_index=True,
    )
    document_type = models.CharField(
        max_length=30, choices=ConsentDocumentType.choices, db_index=True
    )
    version = models.CharField(
        max_length=20,
        help_text="Version string of the legal text accepted (e.g. '1.0.0').",
    )
    accepted_at = models.DateTimeField(auto_now_add=True, db_index=True)

    # Store salted SHA-256 hash instead of raw IP address per DPDP Act data minimisation
    ip_hash = models.CharField(
        max_length=64,
        help_text="Salted SHA-256 hash of client IP address at the time of consent.",
    )

    withdrawn_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Timestamp when optional consent (e.g. marketing) was withdrawn.",
    )

    class Meta:
        db_table = "compliance_consent_records"
        ordering = ["-accepted_at"]
        indexes = [
            models.Index(fields=["user", "document_type"]),
            models.Index(fields=["document_type", "version"]),
        ]

    def __str__(self) -> str:
        return f"{self.user.email} - {self.document_type} (v{self.version})"
