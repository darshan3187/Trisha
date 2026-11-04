"""End-to-end integration tests for multi-document pipeline processing, persistence, and API contracts."""

import io
from decimal import Decimal
from unittest.mock import patch

import fitz  # PyMuPDF
import pytest
from apps.analysis.models import AnalysisJob, JobStatus, Report
from apps.analysis.tasks import process_analysis_job
from ipo_pipeline.extraction.schema import (
    CompanyBasics,
    FinancialsSummary,
    FiscalYearFinancials,
    IssueDetails,
    ObjectOfIssueItem,
    ObjectsOfIssue,
    RiskFactorItem,
    RiskFactorsSummary,
    Sourced,
)
from ipo_pipeline.llm.mock_provider import MockLLMProvider
from rest_framework import status


def _build_synthetic_rhp_pdf() -> io.BytesIO:
    """Construct an RHP PDF with determined price and multi-year financials."""
    doc = fitz.open()

    p1 = doc.new_page()
    p1.insert_text(
        (50, 72),
        "SUMMARY OF THE OFFER\n"
        "Company Name: Apex Logistics Infrastructure Limited\n"
        "Document Type: RHP\n"
        "Issue Size: 1500 Crore INR\n"
        "Fresh Issue: 900 Crore INR\n"
        "Offer for Sale: 600 Crore INR\n"
        "Face Value: Rs 10 per Equity Share\n"
        "Price Band: Rs 450 to Rs 480 per Equity Share\n",
    )

    p2 = doc.new_page()
    p2.insert_text(
        (50, 72),
        "SUMMARY FINANCIAL INFORMATION\n"
        "Period: FY2024\n"
        "Revenue from Operations: 3200 Crore INR\n"
        "Profit After Tax: 450 Crore INR\n"
        "Net Worth: 2100 Crore INR\n"
        "Total Borrowings: 700 Crore INR\n"
        "Diluted EPS: Rs 25.00\n"
        "NAV per Share: Rs 110.00\n"
        "Cash Flow from Operations: 410 Crore INR\n",
    )

    p3 = doc.new_page()
    p3.insert_text(
        (50, 72),
        "OBJECTS OF THE ISSUE\n"
        "Acquisition of Modern Warehousing: 550 Crore INR\n"
        "General Corporate Purposes: 200 Crore INR\n",
    )

    p4 = doc.new_page()
    p4.insert_text(
        (50, 72),
        "RISK FACTORS\n"
        "1. Volatility in fuel prices may adversely affect operating margins.\n"
        "2. Customer concentration in automotive logistics sector.\n",
    )

    buf = io.BytesIO()
    doc.save(buf)
    doc.close()
    buf.seek(0)
    return buf


def _build_synthetic_drhp_pdf() -> io.BytesIO:
    """Construct a DRHP PDF with unstated price band (₹[●] to ₹[●]) and distinct financials."""
    doc = fitz.open()

    p1 = doc.new_page()
    p1.insert_text(
        (50, 72),
        "SUMMARY OF THE OFFER\n"
        "Company Name: SolarPulse Clean Energy Limited\n"
        "Document Type: DRHP\n"
        "Issue Size: 800 Crore INR\n"
        "Fresh Issue: 800 Crore INR\n"
        "Offer for Sale: 0 Crore INR\n"
        "Face Value: Rs 5 per Equity Share\n"
        "Price Band: Rs [●] to Rs [●] per Equity Share\n",
    )

    p2 = doc.new_page()
    p2.insert_text(
        (50, 72),
        "SUMMARY FINANCIAL INFORMATION\n"
        "Period: FY2024\n"
        "Revenue from Operations: 950 Crore INR\n"
        "Profit After Tax: 110 Crore INR\n"
        "Net Worth: 620 Crore INR\n"
        "Total Borrowings: 180 Crore INR\n"
        "Diluted EPS: Rs 8.50\n"
        "NAV per Share: Rs 42.00\n"
        "Cash Flow from Operations: 95 Crore INR\n",
    )

    p3 = doc.new_page()
    p3.insert_text(
        (50, 72),
        "OBJECTS OF THE ISSUE\n"
        "Capital Expenditure for 50MW Solar Plant: 600 Crore INR\n"
        "General Corporate Purposes: 120 Crore INR\n",
    )

    p4 = doc.new_page()
    p4.insert_text(
        (50, 72),
        "RISK FACTORS\n"
        "1. Solar irradiance fluctuations impact annual power generation capacity.\n"
        "2. Regulatory tariff renegotiations with state electricity distribution companies.\n",
    )

    buf = io.BytesIO()
    doc.save(buf)
    doc.close()
    buf.seek(0)
    return buf


@pytest.mark.django_db
class TestMultiDocumentPipelineAndApiIntegration:
    """Tests guaranteeing that multiple filings process independently, without data cross-contamination or mock fallback."""

    def test_independent_rhp_and_drhp_processing_and_persistence(self, auth_client_a, user_a):
        def _mock_generator(prompt, input_text, model_cls):
            if "Apex Logistics" in input_text:
                if model_cls == CompanyBasics:
                    return CompanyBasics(
                        name=Sourced(
                            value="Apex Logistics Infrastructure Limited", status="found", page=1
                        )
                    )
                elif model_cls == FinancialsSummary:
                    return FinancialsSummary(
                        years=[
                            FiscalYearFinancials(
                                period="FY2024",
                                revenue_from_operations=Sourced(
                                    value=3200.0, unit="Crore INR", status="found", page=2
                                ),
                                profit_after_tax=Sourced(value=450.0, status="found", page=2),
                                net_worth=Sourced(value=2100.0, status="found", page=2),
                                total_borrowings=Sourced(value=700.0, status="found", page=2),
                                diluted_eps=Sourced(value=25.0, status="found", page=2),
                                nav_per_share=Sourced(value=110.0, status="found", page=2),
                                cash_flow_from_operations=Sourced(
                                    value=410.0, status="found", page=2
                                ),
                            )
                        ]
                    )
                elif model_cls == IssueDetails:
                    return IssueDetails(
                        total_issue_size=Sourced(value=1500.0, status="found", page=1),
                        fresh_issue_amount=Sourced(value=900.0, status="found", page=1),
                        offer_for_sale_amount=Sourced(value=600.0, status="found", page=1),
                        face_value=Sourced(value=10.0, status="found", page=1),
                        price_band=Sourced(value="Rs 450 to Rs 480", status="found", page=1),
                    )
                elif model_cls == ObjectsOfIssue:
                    return ObjectsOfIssue(
                        items=[
                            ObjectOfIssueItem(
                                description=Sourced(
                                    value="Acquisition of Modern Warehousing",
                                    status="found",
                                    page=3,
                                ),
                                amount=Sourced(value=550.0, status="found", page=3),
                            )
                        ]
                    )
                elif model_cls == RiskFactorsSummary:
                    return RiskFactorsSummary(
                        top_risk_factors=[
                            RiskFactorItem(
                                title=Sourced(
                                    value="Volatility in fuel prices may adversely affect operating margins",
                                    status="found",
                                    page=4,
                                ),
                                page=4,
                            )
                        ]
                    )
            elif "SolarPulse" in input_text:
                if model_cls == CompanyBasics:
                    return CompanyBasics(
                        name=Sourced(
                            value="SolarPulse Clean Energy Limited", status="found", page=1
                        )
                    )
                elif model_cls == FinancialsSummary:
                    return FinancialsSummary(
                        years=[
                            FiscalYearFinancials(
                                period="FY2024",
                                revenue_from_operations=Sourced(
                                    value=950.0, unit="Crore INR", status="found", page=2
                                ),
                                profit_after_tax=Sourced(value=110.0, status="found", page=2),
                                net_worth=Sourced(value=620.0, status="found", page=2),
                                total_borrowings=Sourced(value=180.0, status="found", page=2),
                                diluted_eps=Sourced(value=8.5, status="found", page=2),
                                nav_per_share=Sourced(value=42.0, status="found", page=2),
                                cash_flow_from_operations=Sourced(
                                    value=95.0, status="found", page=2
                                ),
                            )
                        ]
                    )
                elif model_cls == IssueDetails:
                    return IssueDetails(
                        total_issue_size=Sourced(value=800.0, status="found", page=1),
                        fresh_issue_amount=Sourced(value=800.0, status="found", page=1),
                        offer_for_sale_amount=Sourced(value=0.0, status="found", page=1),
                        face_value=Sourced(value=5.0, status="found", page=1),
                        price_band=Sourced(value="Rs [●] to Rs [●]", status="found", page=1),
                    )
                elif model_cls == ObjectsOfIssue:
                    return ObjectsOfIssue(
                        items=[
                            ObjectOfIssueItem(
                                description=Sourced(
                                    value="Capital Expenditure for 50MW Solar Plant",
                                    status="found",
                                    page=3,
                                ),
                                amount=Sourced(value=600.0, status="found", page=3),
                            )
                        ]
                    )
                elif model_cls == RiskFactorsSummary:
                    return RiskFactorsSummary(
                        top_risk_factors=[
                            RiskFactorItem(
                                title=Sourced(
                                    value="Solar irradiance fluctuations impact annual power generation capacity",
                                    status="found",
                                    page=4,
                                ),
                                page=4,
                            )
                        ]
                    )
            return model_cls()

        mock_provider = MockLLMProvider(
            generator_fn=_mock_generator,
            model_name="gemini-3.6-flash",
            fallback_model_name="gemini-3.5-flash",
        )

        with (
            patch("ipo_pipeline.run.GeminiProvider", return_value=mock_provider),
            patch("ipo_pipeline.extraction.extractor.GeminiProvider", return_value=mock_provider),
            patch("ipo_pipeline.risk.llm_review.GeminiProvider", return_value=mock_provider),
        ):
            # 1. Upload Filing 1 (RHP)
            rhp_pdf = _build_synthetic_rhp_pdf()
            rhp_upload = auth_client_a.post(
                "/api/v1/documents/upload/",
                {"file": rhp_pdf, "document_type": "RHP"},
                format="multipart",
            )
            assert rhp_upload.status_code == status.HTTP_201_CREATED
            doc_rhp_id = rhp_upload.data["id"]

            # 2. Upload Filing 2 (DRHP)
            drhp_pdf = _build_synthetic_drhp_pdf()
            drhp_upload = auth_client_a.post(
                "/api/v1/documents/upload/",
                {"file": drhp_pdf, "document_type": "DRHP"},
                format="multipart",
            )
            assert drhp_upload.status_code == status.HTTP_201_CREATED
            doc_drhp_id = drhp_upload.data["id"]

            assert doc_rhp_id != doc_drhp_id

            # 3. Process RHP Job
            job_rhp = AnalysisJob.objects.create(
                document_id=doc_rhp_id,
                status=JobStatus.QUEUED,
            )
            process_analysis_job(str(job_rhp.id), scoring_mode="full")
            job_rhp.refresh_from_db()
            assert job_rhp.status == JobStatus.DONE

            # 4. Process DRHP Job
            job_drhp = AnalysisJob.objects.create(
                document_id=doc_drhp_id,
                status=JobStatus.QUEUED,
            )
            process_analysis_job(str(job_drhp.id), scoring_mode="facts_only")
            job_drhp.refresh_from_db()
            assert job_drhp.status == JobStatus.DONE

            # 5. Verify database persistence
            report_rhp = Report.objects.get(document_id=doc_rhp_id)
            report_drhp = Report.objects.get(document_id=doc_drhp_id)

            assert report_rhp.scoring_mode == "full"
            assert report_drhp.scoring_mode == "facts_only"

            # Check company names extracted independently
            data_rhp = report_rhp.data
            data_drhp = report_drhp.data

            name_rhp = data_rhp["document"]["company_name"]
            name_drhp = data_drhp["document"]["company_name"]
            assert "Apex Logistics" in name_rhp
            assert "SolarPulse" in name_drhp
            assert name_rhp != name_drhp

            # 6. Verify financial statements were preserved in report.json
            assert "financial_statements" in data_rhp
            assert "financial_statements" in data_drhp
            assert len(data_rhp["financial_statements"]) > 0
            assert len(data_drhp["financial_statements"]) > 0

            # RHP FY24 Revenue is 3200
            rev_rhp = data_rhp["financial_statements"][0]["revenue_from_operations"]["value"]
            assert rev_rhp == 3200.0 or str(rev_rhp) == "3200" or str(rev_rhp) == "3200.0"

            # DRHP FY24 Revenue is 950 (not 3200, not hardcoded 1420.50!)
            rev_drhp = data_drhp["financial_statements"][0]["revenue_from_operations"]["value"]
            assert rev_drhp == 950.0 or str(rev_drhp) == "950" or str(rev_drhp) == "950.0"

            # 7. Verify DRHP unstated price produces null valuation multiple, NOT fabricated 24.8x
            pe_drhp = data_drhp["metrics"]["valuation"]["pe_ratio_diluted"]
            assert pe_drhp["value"] is None

            # RHP price band is stated: ₹450-₹480, Diluted EPS 25.0 -> P/E is 18.0x to 19.2x
            pe_rhp = data_rhp["metrics"]["valuation"]["pe_ratio_diluted"]
            assert pe_rhp["value"] is not None
            pe_val = float(pe_rhp["value"])
            assert 17.0 <= pe_val <= 20.0

            # 8. Check API endpoints return the saved isolated data
            rep_rhp_api = auth_client_a.get(f"/api/v1/reports/{report_rhp.id}/")
            assert rep_rhp_api.status_code == status.HTTP_200_OK
            assert rep_rhp_api.data["company_name"] == name_rhp

            rep_drhp_api = auth_client_a.get(f"/api/v1/reports/{report_drhp.id}/")
            assert rep_drhp_api.status_code == status.HTTP_200_OK
            assert rep_drhp_api.data["company_name"] == name_drhp

            # 9. Verify Compare API
            compare_resp = auth_client_a.post(
                "/api/v1/compare/",
                {"document_ids": [str(doc_rhp_id), str(doc_drhp_id)]},
                format="json",
            )
            assert compare_resp.status_code == status.HTTP_200_OK
            assert len(compare_resp.data["comparison"]) == 2
            pe_row = next(r for r in compare_resp.data["matrix"] if "P/E" in r["metric"])
            assert pe_row["values"][str(doc_rhp_id)] != "Not available in this document"
            assert pe_row["values"][str(doc_drhp_id)] == "Not available in this document"

            # 10. Planner API scenario calculator
            plan_resp = auth_client_a.post(
                "/api/v1/planner/scenario/",
                {
                    "issue_price": "480.00",
                    "allotted_shares": 30,
                    "hypothetical_listing_price": "576.00",
                    "estimated_transaction_cost_percent": "0.50",
                },
                format="json",
            )
            assert plan_resp.status_code == status.HTTP_200_OK
            assert Decimal(str(plan_resp.data["total_investment_inr"])) == Decimal("14400.00")
