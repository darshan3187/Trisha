"""Data models for pre-listing exit rule plans."""

import uuid

from django.conf import settings
from django.db import models


class ExitPlan(models.Model):
    """User-defined pre-listing exit rule plan for an analyzed IPO."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="exit_plans",
        db_index=True,
    )
    document = models.ForeignKey(
        "documents.Document",
        on_delete=models.CASCADE,
        related_name="exit_plans",
        db_index=True,
    )
    rules = models.JSONField(
        help_text="User-defined exit conditions, stop loss thresholds, and allocation rules.",
    )
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "planner_exit_plans"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "document"]),
        ]

    def __str__(self) -> str:
        return f"ExitPlan {self.id} (User {self.user.email} - Doc {self.document.sha256[:10]})"
