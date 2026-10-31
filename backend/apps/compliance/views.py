"""Views for statutory consent notices, version tracking, and withdrawal."""

from pathlib import Path

from django.conf import settings
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import ConsentDocumentType, ConsentRecord
from .serializers import (
    AcceptConsentSerializer,
    ConsentRecordSerializer,
    RequiredDocumentItemSerializer,
)
from .utils import hash_ip_address


@extend_schema(responses={200: RequiredDocumentItemSerializer(many=True)})
class RequiredDocumentsView(APIView):
    """List current statutory documents, version identifiers, and draft disclaimer content."""

    permission_classes = [permissions.AllowAny]

    def get(self, request):
        project_root = getattr(
            settings, "PROJECT_ROOT", Path(__file__).resolve().parent.parent.parent.parent
        )
        disclaimer_file = project_root / "legal" / "disclaimer.md"

        disclaimer_text = ""
        if disclaimer_file.exists():
            with open(disclaimer_file, encoding="utf-8") as f:
                disclaimer_text = f.read()

        documents = [
            {
                "document_type": ConsentDocumentType.TERMS,
                "title": "Terms of Service",
                "version": "1.0.0",
                "is_required": True,
                "content": "Standard Terms of Service for educational IPO analysis tools (18+ only).",
            },
            {
                "document_type": ConsentDocumentType.PRIVACY,
                "title": "Privacy Policy",
                "version": "1.0.0",
                "is_required": True,
                "content": "DPDP Act, 2023 compliant privacy notice and data rights disclosure.",
            },
            {
                "document_type": ConsentDocumentType.DISCLAIMER,
                "title": "Statutory Investment Disclaimer (DRAFT - NEEDS LAWYER REVIEW)",
                "version": "1.0.0",
                "is_required": True,
                "content": disclaimer_text,
            },
            {
                "document_type": ConsentDocumentType.MARKETING,
                "title": "Optional Marketing Communications",
                "version": "1.0.0",
                "is_required": False,
                "content": "Optional notifications regarding newly analyzed upcoming IPOs.",
            },
        ]
        return Response({"documents": documents}, status=status.HTTP_200_OK)


@extend_schema(request=AcceptConsentSerializer, responses={201: ConsentRecordSerializer})
class AcceptConsentView(APIView):
    """Record user consent to a specific legal document version."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = AcceptConsentSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        doc_type = serializer.validated_data["document_type"]
        version = serializer.validated_data["version"]

        client_ip = request.META.get("REMOTE_ADDR", "")
        ip_hash = hash_ip_address(client_ip)

        record = ConsentRecord.objects.create(
            user=request.user,
            document_type=doc_type,
            version=version,
            ip_hash=ip_hash,
        )
        return Response(ConsentRecordSerializer(record).data, status=status.HTTP_201_CREATED)


@extend_schema(request=None, responses={200: dict})
class WithdrawMarketingConsentView(APIView):
    """Withdraw consent for marketing communications per DPDP Act rights."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        records = ConsentRecord.objects.filter(
            user=request.user,
            document_type=ConsentDocumentType.MARKETING,
            withdrawn_at__isnull=True,
        )
        count = records.update(withdrawn_at=timezone.now())
        return Response(
            {"message": f"Marketing consent successfully withdrawn ({count} record(s) updated)."},
            status=status.HTTP_200_OK,
        )
