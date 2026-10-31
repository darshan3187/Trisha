"""URL patterns for document management endpoints."""

from django.urls import path

from .views import (
    DocumentDeleteView,
    DocumentDetailView,
    DocumentDownloadView,
    DocumentListView,
    DocumentUploadView,
)

app_name = "documents"

urlpatterns = [
    path("", DocumentListView.as_view(), name="document-list"),
    path("upload/", DocumentUploadView.as_view(), name="document-upload"),
    path("<uuid:pk>/", DocumentDetailView.as_view(), name="document-detail"),
    path("<uuid:pk>/delete/", DocumentDeleteView.as_view(), name="document-delete"),
    path("<uuid:pk>/download/", DocumentDownloadView.as_view(), name="document-download"),
]
