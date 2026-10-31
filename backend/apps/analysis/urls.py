"""URL patterns for analysis jobs orchestration."""

from django.urls import path

from .views import JobStatusView, RetryJobView, StartAnalysisView

app_name = "analysis"

urlpatterns = [
    path("<uuid:document_id>/start/", StartAnalysisView.as_view(), name="start-analysis"),
    path("jobs/<uuid:pk>/", JobStatusView.as_view(), name="job-status"),
    path("jobs/<uuid:pk>/retry/", RetryJobView.as_view(), name="job-retry"),
]
