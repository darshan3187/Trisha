"""Tests for document upload validation, deduplication, quotas, and storage."""

import pytest
from apps.analysis.models import Report
from apps.documents.models import Document, DocumentStatus
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings


@pytest.mark.django_db
class TestDocumentUploadValidation:
    """Rigorous file signature, corruption, and dimension bounds tests."""

    def test_valid_pdf_upload_succeeds(self, auth_client_a, make_sample_pdf):
        pdf_buf = make_sample_pdf(pages=3, text="Valid Prospectus Draft")
        uploaded = SimpleUploadedFile(
            "test_drhp.pdf",
            pdf_buf.getvalue(),
            content_type="application/pdf",
        )
        res = auth_client_a.post(
            "/api/v1/documents/upload/",
            {"file": uploaded, "document_type": "DRHP"},
            format="multipart",
        )
        assert res.status_code == 201
        assert "id" in res.data
        assert res.data["page_count"] == 3
        assert res.data["status"] in ["clean", "ready"]
        assert len(res.data["sha256"]) == 64

    def test_non_pdf_file_rejected(self, auth_client_a):
        # Plain text without %PDF- magic signature
        fake_pdf = SimpleUploadedFile(
            "fake.pdf",
            b"This is just a text file with a .pdf extension.",
            content_type="application/pdf",
        )
        res = auth_client_a.post(
            "/api/v1/documents/upload/",
            {"file": fake_pdf, "document_type": "DRHP"},
            format="multipart",
        )
        assert res.status_code == 400
        assert "header signature" in str(res.data)

    def test_corrupted_pdf_rejected(self, auth_client_a):
        # Starts with %PDF- but contains invalid corrupted byte structure
        corrupted = SimpleUploadedFile(
            "corrupt.pdf",
            b"%PDF-1.4\nSome broken gibberish that cannot be parsed by PyMuPDF\x00\xff\xfe",
            content_type="application/pdf",
        )
        res = auth_client_a.post(
            "/api/v1/documents/upload/",
            {"file": corrupted, "document_type": "DRHP"},
            format="multipart",
        )
        assert res.status_code == 400
        assert "cannot be parsed" in str(res.data).lower() or "corrupt" in str(res.data).lower()

    def test_oversized_file_rejected(self, auth_client_a, make_sample_pdf):
        pdf_buf = make_sample_pdf(pages=1)
        uploaded = SimpleUploadedFile(
            "oversize.pdf", pdf_buf.getvalue(), content_type="application/pdf"
        )
        # Enforce a tiny size limit for testing
        with override_settings(UPLOAD_MAX_FILE_SIZE_BYTES=50):
            res = auth_client_a.post(
                "/api/v1/documents/upload/",
                {"file": uploaded, "document_type": "DRHP"},
                format="multipart",
            )
        assert res.status_code == 400
        assert "exceeds maximum permitted limit" in str(res.data)

    def test_page_count_limit_rejected(self, auth_client_a, make_sample_pdf):
        pdf_buf = make_sample_pdf(pages=5)
        uploaded = SimpleUploadedFile(
            "too_many_pages.pdf", pdf_buf.getvalue(), content_type="application/pdf"
        )
        with override_settings(UPLOAD_MAX_PAGES=3):
            res = auth_client_a.post(
                "/api/v1/documents/upload/",
                {"file": uploaded, "document_type": "DRHP"},
                format="multipart",
            )
        assert res.status_code == 400
        assert "exceeds maximum page threshold" in str(res.data)


@pytest.mark.django_db
class TestDocumentDeduplicationAndQuotas:
    """Test deduplication caching and per-user abuse prevention."""

    def test_sha256_deduplication(self, auth_client_a, user_b, auth_client_b, make_sample_pdf):
        pdf_buf = make_sample_pdf(pages=2, text="Shared Prospectus Content")
        raw_bytes = pdf_buf.getvalue()

        # User A uploads doc
        up_a = SimpleUploadedFile("user_a.pdf", raw_bytes, content_type="application/pdf")
        res_a = auth_client_a.post(
            "/api/v1/documents/upload/",
            {"file": up_a, "document_type": "DRHP"},
            format="multipart",
        )
        assert res_a.status_code == 201
        doc_a_id = res_a.data["id"]

        # Create a report for Document A
        doc_a = Document.objects.get(id=doc_a_id)
        Report.objects.create(
            document=doc_a,
            data={"document": {"company_name": "Cached Corp"}, "scorecard": {"grade": "A"}},
            scoring_mode="facts_only",
        )

        # User B uploads identical file
        up_b = SimpleUploadedFile("user_b.pdf", raw_bytes, content_type="application/pdf")
        res_b = auth_client_b.post(
            "/api/v1/documents/upload/",
            {"file": up_b, "document_type": "DRHP"},
            format="multipart",
        )
        assert res_b.status_code == 201
        doc_b_id = res_b.data["id"]
        doc_b = Document.objects.get(id=doc_b_id)

        # Verify Document B has ready status and immediate report linked
        assert doc_b.status == DocumentStatus.READY
        assert hasattr(doc_b, "report")
        assert doc_b.report.data["document"]["company_name"] == "Cached Corp"

    def test_daily_upload_quota_enforcement(self, auth_client_a, user_a, make_sample_pdf):
        # Create 5 existing documents for today
        for i in range(5):
            Document.objects.create(
                owner=user_a,
                file_path=f"test_{i}.pdf",
                sha256=f"{i}" * 64,
                original_filename=f"doc_{i}.pdf",
                status=DocumentStatus.READY,
            )

        # 6th upload should be throttled (429)
        pdf_buf = make_sample_pdf(pages=1)
        up = SimpleUploadedFile(
            "sixth_upload.pdf", pdf_buf.getvalue(), content_type="application/pdf"
        )
        res = auth_client_a.post(
            "/api/v1/documents/upload/",
            {"file": up, "document_type": "DRHP"},
            format="multipart",
        )
        assert res.status_code == 429
        assert "quota reached" in str(res.data).lower()
