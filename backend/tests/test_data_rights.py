"""Tests for DPDP Act data subject rights (export and erasure)."""

import pytest
from apps.compliance.models import ConsentDocumentType, ConsentRecord
from apps.documents.models import Document, DocumentStatus
from apps.planner.models import ExitPlan


@pytest.mark.django_db
class TestDataRights:
    """Test data portability and erasure requests."""

    def test_export_data_payload(self, auth_client_a, user_a):
        # Create consent record
        ConsentRecord.objects.create(
            user=user_a,
            document_type=ConsentDocumentType.TERMS,
            version="1.0.0",
            ip_hash="a" * 64,
        )
        # Create document
        doc = Document.objects.create(
            owner=user_a,
            file_path="uploads/doc.pdf",
            sha256="7" * 64,
            original_filename="doc.pdf",
            status=DocumentStatus.READY,
        )
        # Create exit plan
        ExitPlan.objects.create(
            user=user_a,
            document=doc,
            rules={"target_gain_percent": 15.0},
        )

        res = auth_client_a.get("/api/v1/data-rights/export/")
        assert res.status_code == 200
        data = res.data
        assert "user_profile" in data
        assert data["user_profile"]["email"] == user_a.email
        assert len(data["consent_records"]) >= 1
        assert len(data["documents_uploaded"]) == 1
        assert len(data["exit_plans"]) == 1

    def test_delete_personal_data(self, auth_client_a, user_a):
        doc = Document.objects.create(
            owner=user_a,
            file_path="uploads/doc.pdf",
            sha256="8" * 64,
            original_filename="doc.pdf",
            status=DocumentStatus.READY,
        )
        ExitPlan.objects.create(
            user=user_a,
            document=doc,
            rules={"target_gain_percent": 10.0},
        )

        res = auth_client_a.delete("/api/v1/data-rights/delete/")
        assert res.status_code == 200

        # Verify docs and plans are erased
        assert Document.objects.filter(owner=user_a).count() == 0
        assert ExitPlan.objects.filter(user=user_a).count() == 0
