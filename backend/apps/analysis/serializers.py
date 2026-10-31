"""Serializers for analysis jobs, reports, citations, and multi-IPO comparisons."""

from django.conf import settings
from rest_framework import serializers

from .models import AnalysisJob, Report


class AnalysisJobSerializer(serializers.ModelSerializer):
    """Execution status and per-stage progress of a background analysis job."""

    document_id = serializers.UUIDField(source="document.id", read_only=True)

    class Meta:
        model = AnalysisJob
        fields = (
            "id",
            "document_id",
            "status",
            "stage_progress",
            "timings",
            "error_code",
            "error_message",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields


class StartAnalysisSerializer(serializers.Serializer):
    """Parameters for initiating a background analysis run."""

    scoring_mode = serializers.ChoiceField(
        choices=[("facts_only", "Facts Only (Default)"), ("full", "Full Evaluation")],
        default="facts_only",
    )


class ReportDetailSerializer(serializers.ModelSerializer):
    """Detailed view of an analyzed IPO prospectus report with statutory educational disclaimer."""

    document_id = serializers.UUIDField(source="document.id", read_only=True)
    company_name = serializers.CharField(source="document.company_name", read_only=True)
    document_type = serializers.CharField(source="document.document_type", read_only=True)
    statutory_disclaimer = serializers.SerializerMethodField()

    class Meta:
        model = Report
        fields = (
            "id",
            "document_id",
            "company_name",
            "document_type",
            "scoring_mode",
            "schema_version",
            "rules_version",
            "disclaimer_key",
            "statutory_disclaimer",
            "data",
            "created_at",
        )
        read_only_fields = fields

    def get_statutory_disclaimer(self, obj) -> str:
        project_root = getattr(settings, "PROJECT_ROOT", None)
        if project_root:
            disclaimer_file = project_root / "legal" / "disclaimer.md"
            if disclaimer_file.exists():
                return disclaimer_file.read_text(encoding="utf-8")
        return (
            "STATUTORY INVESTMENT DISCLAIMER: This platform provides automated quantitative "
            "metrics extraction and rule-based risk flag identification for educational purposes "
            "only. It is NOT SEBI-registered investment advice or a recommendation to invest."
        )


class ReportListSerializer(serializers.ModelSerializer):
    """Lightweight summary for listing analyzed IPO reports."""

    document_id = serializers.UUIDField(source="document.id", read_only=True)
    company_name = serializers.CharField(source="document.company_name", read_only=True)
    document_type = serializers.CharField(source="document.document_type", read_only=True)
    flags_summary = serializers.SerializerMethodField()
    valuation_summary = serializers.SerializerMethodField()

    class Meta:
        model = Report
        fields = (
            "id",
            "document_id",
            "company_name",
            "document_type",
            "scoring_mode",
            "flags_summary",
            "valuation_summary",
            "created_at",
        )
        read_only_fields = fields

    def get_flags_summary(self, obj) -> dict:
        flags = obj.data.get("red_flags", {})
        return flags.get("counts", {})

    def get_valuation_summary(self, obj) -> dict:
        metrics = obj.data.get("metrics", {})
        val = metrics.get("valuation", {})
        return {
            "pe_ratio_diluted": val.get("pe_ratio_diluted", {}).get("value"),
            "pb_ratio_stated": val.get("pb_ratio_stated_nav", {}).get("value"),
            "implied_market_cap": val.get("implied_market_cap", {}).get("value"),
        }


class CitationsLookupSerializer(serializers.Serializer):
    """Target page number parameter for finding all claims referencing that page."""

    page = serializers.IntegerField(min_value=1, required=True)


class CompareRequestSerializer(serializers.Serializer):
    """Request payload comparing 2 to 3 analyzed prospectuses side-by-side."""

    document_ids = serializers.ListField(
        child=serializers.UUIDField(),
        min_length=2,
        max_length=3,
        help_text="Provide exactly 2 or 3 document UUIDs to compare.",
    )
