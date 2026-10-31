"""Tests for statutory consent logging, DPDP IP hashing, and consent withdrawal."""

import pytest
from apps.compliance.models import ConsentDocumentType, ConsentRecord


@pytest.mark.django_db
class TestConsentAndCompliance:
    """Test statutory notices and DPDP-compliant consent records."""

    def test_required_documents_endpoint(self, api_client):
        res = api_client.get("/api/v1/consent/documents/")
        assert res.status_code == 200
        docs = res.data["documents"]
        doc_types = [item["document_type"] for item in docs]
        assert "terms" in doc_types
        assert "privacy" in doc_types
        assert "disclaimer" in doc_types

        # Confirm disclaimer contains draft statutory text
        disclaimer_item = next(item for item in docs if item["document_type"] == "disclaimer")
        assert "SEBI" in disclaimer_item["content"]

    def test_accept_consent_creates_salted_ip_hash(self, auth_client_a, user_a):
        payload = {
            "document_type": ConsentDocumentType.TERMS,
            "version": "1.0.0",
        }
        res = auth_client_a.post(
            "/api/v1/consent/accept/", payload, format="json", REMOTE_ADDR="192.168.1.100"
        )
        assert res.status_code == 201

        record = ConsentRecord.objects.filter(
            user=user_a, document_type=ConsentDocumentType.TERMS
        ).first()
        assert record is not None
        assert record.version == "1.0.0"
        # Confirm IP address is NOT stored in plain text
        assert "192.168.1.100" not in record.ip_hash
        # Confirm valid 64-char hex SHA-256 hash
        assert len(record.ip_hash) == 64

    def test_withdraw_marketing_consent(self, auth_client_a, user_a):
        # Create marketing consent record
        ConsentRecord.objects.create(
            user=user_a,
            document_type=ConsentDocumentType.MARKETING,
            version="1.0.0",
            ip_hash="0" * 64,
        )
        res = auth_client_a.post("/api/v1/consent/withdraw-marketing/")
        assert res.status_code == 200

        record = ConsentRecord.objects.filter(
            user=user_a, document_type=ConsentDocumentType.MARKETING
        ).first()
        assert record.withdrawn_at is not None
