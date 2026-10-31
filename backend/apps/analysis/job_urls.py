"""URL patterns for direct job status and retry access."""

from django.urls import path

from .views import JobStatusView, RetryJobView

urlpatterns = [
    path("<uuid:pk>/", JobStatusView.as_view(), name="job-status"),
    path("<uuid:pk>/retry/", RetryJobView.as_view(), name="job-retry"),
]
