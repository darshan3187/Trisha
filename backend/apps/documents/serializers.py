"""Serializers for document upload, listing, and inspection."""

import hashlib

import fitz  # PyMuPDF for signature and page count verification
from django.conf import settings
from rest_framework import serializers

from .models import Document
from .scanner import get_upload_scanner
from .storage import get_document_storage


class DocumentUploadSerializer(serializers.Serializer):
    """File upload serializer with rigorous binary signature, size, and page bounds checks."""

    file = serializers.FileField(required=True)
    document_type = serializers.ChoiceField(
        choices=[("DRHP", "DRHP"), ("RHP", "RHP")], default="DRHP"
    )

    def validate_file(self, uploaded_file):
        # 1. Size Limit Check
        max_size = getattr(settings, "UPLOAD_MAX_FILE_SIZE_BYTES", 50 * 1024 * 1024)
        if uploaded_file.size > max_size:
            max_mb = max_size // (1024 * 1024)
            raise serializers.ValidationError(
                f"File size exceeds maximum permitted limit of {max_mb} MB."
            )

        # 2. Binary Magic Header Check (%PDF-)
        uploaded_file.seek(0)
        header = uploaded_file.read(1024)
        uploaded_file.seek(0)

        if b"%PDF-" not in header:
            raise serializers.ValidationError(
                "Invalid file format: File does not contain a valid %PDF- header signature."
            )

        # 3. Page Count and Corruption Check via PyMuPDF
        try:
            doc = fitz.open(stream=uploaded_file.read(), filetype="pdf")
            page_count = doc.page_count
            doc.close()
            uploaded_file.seek(0)
        except Exception as e:
            raise serializers.ValidationError(
                f"Corrupted or encrypted PDF document cannot be parsed: {e}"
            ) from e

        max_pages = getattr(settings, "UPLOAD_MAX_PAGES", 600)
        if page_count > max_pages:
            raise serializers.ValidationError(
                f"Document exceeds maximum page threshold ({page_count} > {max_pages} pages)."
            )

        return uploaded_file

    def save(self, owner=None, visibility=None) -> Document:
        uploaded_file = self.validated_data["file"]
        doc_type = self.validated_data.get("document_type", "DRHP")

        # Compute SHA-256 digest
        hasher = hashlib.sha256()
        uploaded_file.seek(0)
        for chunk in uploaded_file.chunks():
            hasher.update(chunk)
        digest = hasher.hexdigest()
        uploaded_file.seek(0)

        # Read page count
        doc = fitz.open(stream=uploaded_file.read(), filetype="pdf")
        page_count = doc.page_count
        doc.close()
        uploaded_file.seek(0)

        # Save to randomized storage
        storage = get_document_storage()
        storage_key = storage.save(uploaded_file)
        abs_path = storage.get_absolute_path(storage_key)

        # Run upload scanner
        scanner = get_upload_scanner()
        is_clean, scan_msg = scanner.scan(abs_path)
        status_val = "clean" if is_clean else "quarantined"

        doc_visibility = (
            visibility if visibility is not None else ("public" if not owner else "private")
        )

        document = Document.objects.create(
            owner=owner,
            visibility=doc_visibility,
            file_path=storage_key,
            sha256=digest,
            original_filename=uploaded_file.name[:255],
            document_type=doc_type,
            status=status_val,
            page_count=page_count,
            file_size_bytes=uploaded_file.size,
        )
        return document


class DocumentListSerializer(serializers.ModelSerializer):
    """List serializer for documents."""

    has_analysis = serializers.SerializerMethodField()

    class Meta:
        model = Document
        fields = (
            "id",
            "original_filename",
            "sha256",
            "document_type",
            "company_name",
            "status",
            "visibility",
            "page_count",
            "file_size_bytes",
            "has_analysis",
            "created_at",
        )
        read_only_fields = fields

    def get_has_analysis(self, obj) -> bool:
        return hasattr(obj, "report") or obj.jobs.filter(status="done").exists()


class DocumentDetailSerializer(serializers.ModelSerializer):
    """Full detail serializer for an offer document."""

    report_id = serializers.SerializerMethodField()
    latest_job_id = serializers.SerializerMethodField()

    class Meta:
        model = Document
        fields = (
            "id",
            "original_filename",
            "sha256",
            "document_type",
            "company_name",
            "status",
            "visibility",
            "page_count",
            "file_size_bytes",
            "report_id",
            "latest_job_id",
            "created_at",
        )
        read_only_fields = fields

    def get_report_id(self, obj) -> str | None:
        if hasattr(obj, "report"):
            return str(obj.report.id)
        return None

    def get_latest_job_id(self, obj) -> str | None:
        latest = obj.jobs.order_by("-created_at").first()
        return str(latest.id) if latest else None
