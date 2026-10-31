"""URL patterns for DPDP Act data rights endpoints."""

from django.urls import path

from .data_rights_views import DeleteDataView, ExportDataView

app_name = "data_rights"

urlpatterns = [
    path("export/", ExportDataView.as_view(), name="export-data"),
    path("delete/", DeleteDataView.as_view(), name="delete-data"),
]
