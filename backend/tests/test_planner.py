"""Tests for exit rules management, wording guard enforcement, and scenario calculation."""

import pytest
from apps.documents.models import Document, DocumentStatus
from apps.planner.models import ExitPlan


@pytest.fixture
def user_doc(db, user_a):
    return Document.objects.create(
        owner=user_a,
        file_path="uploads/doc.pdf",
        sha256="9" * 64,
        original_filename="doc.pdf",
        status=DocumentStatus.READY,
    )


@pytest.mark.django_db
class TestExitPlanCRUDAndWordingGuard:
    """Test exit rule plan storage and strict wording guard rejection of advisory terms."""

    def test_create_exit_plan_neutral_notes_success(self, auth_client_a, user_doc):
        payload = {
            "document_id": str(user_doc.id),
            "rules": {
                "target_gain_percent": "20.00",
                "stop_loss_percent": "7.50",
                "sell_quantity_percent": "50.00",
                "strategy_note": "Executing partial exit at pre-determined technical threshold.",
            },
        }
        res = auth_client_a.post("/api/v1/planner/", payload, format="json")
        assert res.status_code == 201
        assert "id" in res.data
        plan = ExitPlan.objects.get(id=res.data["id"])
        assert plan.rules["target_gain_percent"] == 20.0

    @pytest.mark.parametrize(
        "forbidden_note",
        [
            "This is the best IPO to buy on listing day.",
            "You must sell immediately at open.",
            "Target price is 850 INR per share.",
            "We recommend to subscribe for listing gains.",
            "Guaranteed return of 40% guaranteed.",
        ],
    )
    def test_wording_guard_rejects_advisory_notes(self, auth_client_a, user_doc, forbidden_note):
        payload = {
            "document_id": str(user_doc.id),
            "rules": {
                "target_gain_percent": "15.00",
                "stop_loss_percent": "5.00",
                "strategy_note": forbidden_note,
            },
        }
        res = auth_client_a.post("/api/v1/planner/", payload, format="json")
        assert res.status_code == 400
        assert "Forbidden advisory term" in str(res.data)

    def test_get_and_update_exit_plan(self, auth_client_a, user_doc, user_a):
        plan = ExitPlan.objects.create(
            user=user_a,
            document=user_doc,
            rules={"target_gain_percent": "10.00", "sell_quantity_percent": "100.00"},
        )
        res = auth_client_a.get(f"/api/v1/planner/{plan.id}/")
        assert res.status_code == 200

        update_payload = {
            "document_id": str(user_doc.id),
            "rules": {"target_gain_percent": "18.50", "strategy_note": "Updated neutral note"},
        }
        res_up = auth_client_a.put(f"/api/v1/planner/{plan.id}/", update_payload, format="json")
        assert res_up.status_code == 200
        plan.refresh_from_db()
        assert plan.rules["target_gain_percent"] == 18.5


@pytest.mark.django_db
class TestScenarioCalculator:
    """Test pure Decimal arithmetic calculations and neutral educational disclaimers."""

    def test_exact_decimal_arithmetic(self, auth_client_a):
        payload = {
            "issue_price": "100.00",
            "allotted_shares": 100,
            "hypothetical_listing_price": "120.00",
            "estimated_transaction_cost_percent": "0.20",
        }
        res = auth_client_a.post("/api/v1/planner/calculate/", payload, format="json")
        assert res.status_code == 200
        data = res.data

        # 100 * 100 = 10,000.00
        assert data["total_investment_inr"] == "10000.00"
        # 120 * 100 = 12,000.00
        assert data["hypothetical_gross_proceeds_inr"] == "12000.00"
        # (10000 + 12000) * 0.002 = 44.00
        assert data["estimated_transaction_costs_inr"] == "44.00"
        # 12000 - 10000 - 44 = 1956.00
        assert data["hypothetical_net_profit_or_loss_inr"] == "1956.00"
        # (120 - 100) / 100 * 100 = 20.00%
        assert data["hypothetical_gain_or_loss_percent"] == "20.00"
        # Check disclaimer is present and neutral
        assert "hypothetical" in data["disclaimer"].lower()

    def test_negative_price_rejected(self, auth_client_a):
        payload = {
            "issue_price": "-10.00",
            "allotted_shares": 100,
            "hypothetical_listing_price": "120.00",
        }
        res = auth_client_a.post("/api/v1/planner/calculate/", payload, format="json")
        assert res.status_code == 400
