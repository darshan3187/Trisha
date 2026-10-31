"""Tests for report retrieval, citations indexing, and multi-IPO comparisons."""

import pytest
from apps.analysis.models import Report
from apps.documents.models import Document, DocumentStatus


@pytest.fixture
def sample_report_a(db, user_a):
    doc = Document.objects.create(
        owner=user_a,
        file_path="uploads/alpha.pdf",
        sha256="1" * 64,
        original_filename="alpha_drhp.pdf",
        status=DocumentStatus.READY,
        company_name="Alpha Tech Ltd",
    )
    return Report.objects.create(
        document=doc,
        scoring_mode="facts_only",
        data={
            "document": {"company_name": "Alpha Tech Ltd", "doc_hash": doc.sha256},
            "red_flags": {
                "counts": {"critical": 0, "high": 1},
                "flags": [
                    {
                        "id": "FLAG_PLEDGE",
                        "title": "Promoter Pledge High",
                        "severity": "high",
                        "explanation": "Promoters have pledged 78% of equity.",
                        "evidence": [{"page": 12, "snippet": "78% pledged"}],
                    }
                ],
            },
            "llm_review": {
                "themes": [
                    {
                        "theme_title": "Supply Chain Vulnerability",
                        "summary": "Single supplier dependencies in East Asia.",
                        "page_references": [12, 45],
                        "supporting_headings": ["Risk Factors - Item 4"],
                    }
                ]
            },
            "metrics": {
                "valuation": {
                    "pe_ratio_diluted": {"value": 28.4},
                    "pb_ratio_stated_nav": {"value": 4.2},
                    "implied_market_cap": {"value": 5200.0},
                }
            },
        },
    )


@pytest.fixture
def sample_report_b(db, user_a):
    doc = Document.objects.create(
        owner=user_a,
        file_path="uploads/beta.pdf",
        sha256="2" * 64,
        original_filename="beta_drhp.pdf",
        status=DocumentStatus.READY,
        company_name="Beta Biotech Ltd",
    )
    return Report.objects.create(
        document=doc,
        scoring_mode="facts_only",
        data={
            "document": {"company_name": "Beta Biotech Ltd", "doc_hash": doc.sha256},
            "red_flags": {"counts": {"critical": 1, "high": 0}, "flags": []},
            "llm_review": {"themes": []},
            "metrics": {
                "valuation": {
                    "pe_ratio_diluted": {"value": 45.1},
                    "pb_ratio_stated_nav": {"value": 6.8},
                    "implied_market_cap": {"value": 11000.0},
                }
            },
        },
    )


@pytest.mark.django_db
class TestReportsAndCitations:
    """Test detailed report inspection and page citations."""

    def test_report_detail_contains_disclaimer(self, auth_client_a, sample_report_a):
        res = auth_client_a.get(f"/api/v1/reports/{sample_report_a.id}/")
        assert res.status_code == 200
        assert res.data["disclaimer_key"] == "STANDARD_EDUCATIONAL_DISCLAIMER_V1"
        assert "statutory_disclaimer" in res.data
        assert "SEBI" in res.data["statutory_disclaimer"]
        assert res.data["company_name"] == "Alpha Tech Ltd"

    def test_report_list(self, auth_client_a, sample_report_a, sample_report_b):
        res = auth_client_a.get("/api/v1/reports/")
        assert res.status_code == 200
        assert len(res.data["results"]) >= 2

    def test_citations_lookup_page_match(self, auth_client_a, sample_report_a):
        res = auth_client_a.get(f"/api/v1/reports/{sample_report_a.id}/citations/?page=12")
        assert res.status_code == 200
        assert res.data["matches_count"] == 2
        categories = [c["category"] for c in res.data["citations"]]
        assert "red_flag" in categories
        assert "risk_theme" in categories

    def test_citations_lookup_no_match(self, auth_client_a, sample_report_a):
        res = auth_client_a.get(f"/api/v1/reports/{sample_report_a.id}/citations/?page=999")
        assert res.status_code == 200
        assert res.data["matches_count"] == 0
        assert res.data["citations"] == []

    def test_citations_lookup_missing_page(self, auth_client_a, sample_report_a):
        res = auth_client_a.get(f"/api/v1/reports/{sample_report_a.id}/citations/")
        assert res.status_code == 400


@pytest.mark.django_db
class TestReportComparison:
    """Test side-by-side prospectus comparison matrix."""

    def test_compare_two_reports_success(self, auth_client_a, sample_report_a, sample_report_b):
        payload = {
            "document_ids": [
                str(sample_report_a.document.id),
                str(sample_report_b.document.id),
            ]
        }
        res = auth_client_a.post("/api/v1/compare/", payload, format="json")
        assert res.status_code == 200
        assert len(res.data["comparison"]) == 2

    def test_compare_single_report_rejected(self, auth_client_a, sample_report_a):
        payload = {"document_ids": [str(sample_report_a.document.id)]}
        res = auth_client_a.post("/api/v1/compare/", payload, format="json")
        assert res.status_code == 400

    def test_compare_four_reports_rejected(self, auth_client_a, sample_report_a):
        payload = {"document_ids": [str(sample_report_a.document.id)] * 4}
        res = auth_client_a.post("/api/v1/compare/", payload, format="json")
        assert res.status_code == 400
