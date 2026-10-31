"""Strict IDOR (Insecure Direct Object Reference) and ownership access control tests."""

import pytest
from apps.analysis.models import AnalysisJob, JobStatus, Report
from apps.documents.models import Document, DocumentStatus, DocumentVisibility
from apps.planner.models import ExitPlan


@pytest.fixture
def doc_user_a(db, user_a):
    """Document owned strictly by User A."""
    return Document.objects.create(
        owner=user_a,
        file_path="uploads/test_doc_a.pdf",
        sha256="a" * 64,
        original_filename="user_a_drhp.pdf",
        status=DocumentStatus.READY,
        visibility=DocumentVisibility.PRIVATE,
        page_count=50,
        file_size_bytes=1024,
    )


@pytest.fixture
def public_doc(db):
    """Public benchmark prospectus (no individual owner)."""
    return Document.objects.create(
        owner=None,
        file_path="benchmarks/public_rhp.pdf",
        sha256="b" * 64,
        original_filename="benchmark_rhp.pdf",
        status=DocumentStatus.READY,
        visibility=DocumentVisibility.PUBLIC,
        page_count=100,
        file_size_bytes=2048,
    )


@pytest.fixture
def job_user_a(db, doc_user_a):
    """Analysis job associated with User A's document."""
    return AnalysisJob.objects.create(
        document=doc_user_a,
        status=JobStatus.DONE,
        stage_progress={"parse": "done", "assemble": "done"},
    )


@pytest.fixture
def report_user_a(db, doc_user_a):
    """Report generated for User A's document."""
    return Report.objects.create(
        document=doc_user_a,
        scoring_mode="facts_only",
        data={
            "document": {"company_name": "Alpha Ltd"},
            "doc_hash": doc_user_a.sha256,
            "risk_flags": [
                {
                    "title": "Promoter Pledge",
                    "evidence": [{"page": 12, "snippet": "75% pledged"}],
                }
            ],
        },
    )


@pytest.fixture
def exit_plan_user_a(db, user_a, doc_user_a):
    """Exit plan created by User A."""
    return ExitPlan.objects.create(
        user=user_a,
        document=doc_user_a,
        rules={
            "target_listing_gain_pct": 15.0,
            "stop_loss_pct": 5.0,
            "holding_horizon_days": 30,
            "notes": "Strict neutral rules without advice.",
        },
    )


@pytest.mark.django_db
class TestDocumentIDOR:
    """Ensure User B cannot view, download, or delete User A's private documents."""

    def test_user_b_cannot_get_user_a_document(self, auth_client_b, doc_user_a):
        res = auth_client_b.get(f"/api/v1/documents/{doc_user_a.id}/")
        assert res.status_code in [403, 404]

    def test_user_b_cannot_delete_user_a_document(self, auth_client_b, doc_user_a):
        res = auth_client_b.delete(f"/api/v1/documents/{doc_user_a.id}/delete/")
        assert res.status_code in [403, 404]
        # Verify document still exists in DB
        assert Document.objects.filter(id=doc_user_a.id).exists()

    def test_user_b_cannot_download_user_a_document(self, auth_client_b, doc_user_a):
        res = auth_client_b.get(f"/api/v1/documents/{doc_user_a.id}/download/")
        assert res.status_code in [403, 404]

    def test_both_users_can_read_public_document(self, auth_client_a, auth_client_b, public_doc):
        res_a = auth_client_a.get(f"/api/v1/documents/{public_doc.id}/")
        assert res_a.status_code == 200

        res_b = auth_client_b.get(f"/api/v1/documents/{public_doc.id}/")
        assert res_b.status_code == 200


@pytest.mark.django_db
class TestJobAndReportIDOR:
    """Ensure User B cannot inspect or trigger jobs/reports for User A's documents."""

    def test_user_b_cannot_view_job_status(self, auth_client_b, job_user_a):
        res = auth_client_b.get(f"/api/v1/jobs/{job_user_a.id}/")
        assert res.status_code in [403, 404]

    def test_user_b_cannot_retry_user_a_job(self, auth_client_b, job_user_a):
        res = auth_client_b.post(f"/api/v1/jobs/{job_user_a.id}/retry/")
        assert res.status_code in [403, 404]

    def test_user_b_cannot_view_user_a_report(self, auth_client_b, report_user_a):
        res = auth_client_b.get(f"/api/v1/reports/{report_user_a.id}/")
        assert res.status_code in [403, 404]

    def test_user_b_cannot_view_citations(self, auth_client_b, report_user_a):
        res = auth_client_b.get(f"/api/v1/reports/{report_user_a.id}/citations/?page=12")
        assert res.status_code in [403, 404]


@pytest.mark.django_db
class TestPlannerIDOR:
    """Ensure User B cannot read, modify, or delete User A's exit plans."""

    def test_user_b_cannot_get_user_a_exit_plan(self, auth_client_b, exit_plan_user_a):
        res = auth_client_b.get(f"/api/v1/planner/{exit_plan_user_a.id}/")
        assert res.status_code in [403, 404]

    def test_user_b_cannot_update_user_a_exit_plan(self, auth_client_b, exit_plan_user_a):
        payload = {
            "rules": {
                "target_listing_gain_pct": 25.0,
                "stop_loss_pct": 5.0,
                "holding_horizon_days": 30,
            }
        }
        res = auth_client_b.patch(f"/api/v1/planner/{exit_plan_user_a.id}/", payload, format="json")
        assert res.status_code in [403, 404]
        exit_plan_user_a.refresh_from_db()
        assert exit_plan_user_a.rules["target_listing_gain_pct"] == 15.0

    def test_user_b_cannot_delete_user_a_exit_plan(self, auth_client_b, exit_plan_user_a):
        res = auth_client_b.delete(f"/api/v1/planner/{exit_plan_user_a.id}/")
        assert res.status_code in [403, 404]
        assert ExitPlan.objects.filter(id=exit_plan_user_a.id).exists()
