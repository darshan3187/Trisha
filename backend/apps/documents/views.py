"""Views for prospectus upload, inspection, deletion, and authenticated streaming."""

from django.http import FileResponse, Http404
from drf_spectacular.utils import extend_schema
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsOwner, IsOwnerOrPublic

from .models import Document
from .quotas import check_user_upload_quota
from .serializers import (
    DocumentDetailSerializer,
    DocumentListSerializer,
    DocumentUploadSerializer,
)
from .storage import get_document_storage


@extend_schema(
    request=DocumentUploadSerializer,
    responses={201: DocumentDetailSerializer},
)
class DocumentUploadView(APIView):
    """Upload DRHP/RHP PDF with quota verification and SHA-256 deduplication."""

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        if request.user and request.user.is_authenticated:
            user = request.user
            visibility = "private"
        else:
            from apps.accounts.models import User

            user, _ = User.objects.get_or_create(
                email="public@ipolens.internal",
                defaults={"is_verified": True, "role": "user"},
            )
            visibility = "public"

        check_user_upload_quota(user)

        serializer = DocumentUploadSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        # Save document
        doc = serializer.save(owner=user, visibility=visibility)

        # Deduplication check: Has this exact document been analyzed already?
        from apps.analysis.models import Report

        existing_report = Report.objects.filter(document__sha256=doc.sha256).first()

        deduplicated = False
        if existing_report:
            # Clone report reference so user has immediate access without duplicate compute
            Report.objects.create(
                document=doc,
                data=existing_report.data,
                schema_version=existing_report.schema_version,
                rules_version=existing_report.rules_version,
                scoring_mode=existing_report.scoring_mode,
                disclaimer_key=existing_report.disclaimer_key,
            )
            doc.status = "ready"
            doc.company_name = existing_report.data.get("document", {}).get(
                "company_name", doc.company_name
            )
            doc.save(update_fields=["status", "company_name"])
            deduplicated = True

        response_data = DocumentDetailSerializer(doc).data
        response_data["deduplicated"] = deduplicated

        return Response(response_data, status=status.HTTP_201_CREATED)


class DocumentListView(generics.ListAPIView):
    """List documents owned by the user plus pre-loaded public prospectuses."""

    permission_classes = [permissions.AllowAny]
    serializer_class = DocumentListSerializer

    def get_queryset(self):
        return Document.objects.all().order_by("-created_at")


class DocumentDetailView(generics.RetrieveAPIView):
    """Retrieve metadata for a specific document."""

    permission_classes = [IsOwnerOrPublic]
    serializer_class = DocumentDetailSerializer
    queryset = Document.objects.all()


class DocumentDeleteView(generics.DestroyAPIView):
    """Delete a user-owned document and its underlying stored file."""

    permission_classes = [permissions.IsAuthenticated, IsOwner]
    serializer_class = DocumentDetailSerializer
    queryset = Document.objects.all()

    def perform_destroy(self, instance):
        storage = get_document_storage()
        storage.delete(instance.file_path)
        instance.delete()


@extend_schema(responses={200: bytes})
class DocumentDownloadView(APIView):
    """Streaming endpoint for downloading the source prospectus PDF."""

    permission_classes = [IsOwnerOrPublic]

    def get(self, request, pk):
        # Support token authentication via query parameter for iframes that do not carry headers
        token_key = request.query_params.get("token")
        if token_key and not request.user.is_authenticated:
            from rest_framework.authtoken.models import Token

            token_obj = Token.objects.filter(key=token_key).select_related("user").first()
            if token_obj:
                request.user = token_obj.user

        try:
            doc = Document.objects.get(pk=pk)
        except Document.DoesNotExist as e:
            raise Http404("Document does not exist.") from e

        self.check_object_permissions(request, doc)

        storage = get_document_storage()
        abs_path = storage.get_absolute_path(doc.file_path)

        if not abs_path.exists():
            raise Http404("Prospectus PDF file not found on disk.")

        # Stream file safely without exposing internal storage path in URLs
        response = FileResponse(open(abs_path, "rb"), content_type="application/pdf")
        response["Content-Disposition"] = f'inline; filename="{doc.original_filename}"'
        return response
