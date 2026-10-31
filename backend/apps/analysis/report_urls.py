"""URL patterns for report retrieval and citation lookups."""

from django.urls import path

from .views import CitationsLookupView, ReportDetailView, ReportListView

app_name = "reports"

urlpatterns = [
    path("", ReportListView.as_view(), name="report-list"),
    path("<uuid:pk>/", ReportDetailView.as_view(), name="report-detail"),
    path("<uuid:pk>/citations/", CitationsLookupView.as_view(), name="citations-lookup"),
]
