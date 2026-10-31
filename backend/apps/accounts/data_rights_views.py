"""Data rights export and erasure endpoints complying with the DPDP Act."""

from drf_spectacular.utils import extend_schema
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.compliance.models import ConsentRecord
from apps.documents.models import Document
from apps.planner.models import ExitPlan

from .serializers import UserProfileSerializer


@extend_schema(responses={200: dict})
class ExportDataView(APIView):
    """Export complete portable JSON summary of user's personal data, consent, plans, and uploads."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user

        # User profile
        profile = UserProfileSerializer(user).data

        # Consent history
        consents = list(
            ConsentRecord.objects.filter(user=user).values(
                "document_type", "version", "accepted_at", "withdrawn_at"
            )
        )

        # Uploaded documents metadata
        documents = list(
            Document.objects.filter(owner=user).values(
                "id",
                "original_filename",
                "sha256",
                "document_type",
                "company_name",
                "status",
                "page_count",
                "file_size_bytes",
                "created_at",
            )
        )

        # Exit plans
        plans = list(
            ExitPlan.objects.filter(user=user).values(
                "id", "document_id", "rules", "created_at", "updated_at"
            )
        )

        export_payload = {
            "user_profile": profile,
            "consent_records": consents,
            "documents_uploaded": documents,
            "exit_plans": plans,
        }

        return Response(export_payload, status=status.HTTP_200_OK)


@extend_schema(request=None, responses={200: dict})
class DeleteDataView(APIView):
    """Erase user's uploaded documents and personal data while keeping account active."""

    permission_classes = [permissions.IsAuthenticated]

    def delete(self, request):
        user = request.user

        # Remove user's exit plans
        ExitPlan.objects.filter(user=user).delete()

        # Remove user's uploaded documents (files deleted via model/storage cleanup)
        docs = Document.objects.filter(owner=user)
        for doc in docs:
            doc.delete()

        return Response(
            {"message": "User documents and exit plans have been erased successfully."},
            status=status.HTTP_200_OK,
        )
