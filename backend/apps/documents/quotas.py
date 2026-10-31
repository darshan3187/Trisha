"""Quota and concurrency limiting for document processing."""

from django.conf import settings
from django.utils import timezone
from rest_framework.exceptions import Throttled

from .models import Document


def check_user_upload_quota(user) -> None:
    """Check if the user has reached their daily upload quota."""
    if not user.is_authenticated or user.role == "admin":
        return

    daily_limit = getattr(settings, "USER_DAILY_UPLOAD_LIMIT", 5)
    today_start = timezone.now().replace(hour=0, minute=0, second=0, microsecond=0)

    uploads_today = Document.objects.filter(owner=user, created_at__gte=today_start).count()

    if uploads_today >= daily_limit:
        raise Throttled(
            detail=f"Daily upload quota reached ({daily_limit} documents/day). Please try again tomorrow."
        )


def check_user_concurrency(user) -> None:
    """Check if user has exceeded their maximum allowed concurrent running jobs."""
    if not user.is_authenticated or user.role == "admin":
        return

    from apps.analysis.models import AnalysisJob

    max_concurrent = getattr(settings, "USER_MAX_CONCURRENT_JOBS", 2)
    running_jobs = AnalysisJob.objects.filter(
        document__owner=user, status__in=["queued", "running"]
    ).count()

    if running_jobs >= max_concurrent:
        raise Throttled(
            detail=(
                f"You have {running_jobs} analysis job(s) in progress. "
                f"Limit is {max_concurrent} concurrent jobs. Please wait for them to finish."
            )
        )
