"""URL configuration for IPO Analyzer backend application."""

from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView


def health_check(request):
    """Unauthenticated health status probe returning no sensitive system data."""
    return JsonResponse({"status": "ok", "service": "ipo-analyzer-api"})


urlpatterns = [
    # Health probe
    path("health/", health_check, name="health-check"),
    # Admin Panel
    path("admin/", admin.site.urls),
    # OpenAPI Schema
    path("api/v1/schema/", SpectacularAPIView.as_view(), name="schema"),
    path(
        "api/v1/schema/swagger-ui/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger-ui",
    ),
    # Versioned API Endpoints
    path("api/v1/auth/", include("apps.accounts.urls")),
    path("api/v1/consent/", include("apps.compliance.urls")),
    path("api/v1/documents/", include("apps.documents.urls")),
    path("api/v1/analysis/", include("apps.analysis.urls")),
    path("api/v1/jobs/", include("apps.analysis.job_urls")),
    path("api/v1/reports/", include("apps.analysis.report_urls")),
    path("api/v1/compare/", include("apps.analysis.compare_urls")),
    path("api/v1/planner/", include("apps.planner.urls")),
    path("api/v1/data-rights/", include("apps.accounts.data_rights_urls")),
]
