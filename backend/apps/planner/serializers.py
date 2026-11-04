"""Serializers for exit rule plans and scenario calculator."""

from decimal import Decimal

from ipo_pipeline.compliance.wording_guard import WordingGuard
from rest_framework import serializers

from apps.documents.models import Document

from .models import ExitPlan

guard = WordingGuard()


class ExitPlanRuleSchemaSerializer(serializers.Serializer):
    """Schema validating the structured rules JSON of an ExitPlan."""

    target_gain_percent = serializers.DecimalField(
        max_digits=6, decimal_places=2, required=False, allow_null=True
    )
    stop_loss_percent = serializers.DecimalField(
        max_digits=6, decimal_places=2, required=False, allow_null=True
    )
    sell_quantity_percent = serializers.DecimalField(
        max_digits=5,
        decimal_places=2,
        min_value=Decimal("1.0"),
        max_value=Decimal("100.0"),
        default=Decimal("100.0"),
    )
    strategy_note = serializers.CharField(
        max_length=500, required=False, allow_blank=True, default=""
    )

    def validate_strategy_note(self, value: str) -> str:
        # Run compliance wording guard to reject any advice terms in user notes
        violations = guard.check_text(value)
        if violations:
            forbidden = ", ".join(repr(v.term) for v in violations)
            raise serializers.ValidationError(
                f"Regulatory compliance violation: Forbidden advisory term(s) detected ({forbidden}). "
                "Advisory recommendations and return claims are strictly prohibited."
            )
        return value


class ExitPlanSerializer(serializers.ModelSerializer):
    """Serializer for user exit rule plans."""

    document_id = serializers.UUIDField(write_only=True)
    document_title = serializers.CharField(source="document.original_filename", read_only=True)

    class Meta:
        model = ExitPlan
        fields = (
            "id",
            "document_id",
            "document_title",
            "rules",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "document_title", "created_at", "updated_at")

    def to_internal_value(self, data):
        data = data.copy() if hasattr(data, "copy") else dict(data)
        if "rules" not in data:
            rule_keys = [
                "target_gain_percent",
                "stop_loss_percent",
                "sell_quantity_percent",
                "strategy_note",
            ]
            rules = {k: data.pop(k) for k in rule_keys if k in data}
            if rules:
                data["rules"] = rules
        return super().to_internal_value(data)

    def to_representation(self, instance):
        ret = super().to_representation(instance)
        rules = ret.get("rules") or {}
        for k, v in rules.items():
            if k not in ret:
                ret[k] = v
        return ret

    def validate_document_id(self, value):
        user = self.context["request"].user
        doc = Document.objects.filter(pk=value).first()
        if not doc:
            raise serializers.ValidationError("Document does not exist.")
        if doc.visibility != "public" and doc.owner != user and user.role != "admin":
            raise serializers.ValidationError("You do not have access to this document.")
        return value

    def validate_rules(self, value: dict) -> dict:
        rule_serializer = ExitPlanRuleSchemaSerializer(data=value)
        if not rule_serializer.is_valid():
            raise serializers.ValidationError(rule_serializer.errors)
        clean = {}
        for k, v in rule_serializer.validated_data.items():
            if isinstance(v, Decimal):
                clean[k] = float(v)
            else:
                clean[k] = v
        return clean

    def create(self, validated_data: dict) -> ExitPlan:
        doc_id = validated_data.pop("document_id")
        user = self.context["request"].user
        doc = Document.objects.get(pk=doc_id)
        return ExitPlan.objects.create(user=user, document=doc, **validated_data)


class ScenarioRequestSerializer(serializers.Serializer):
    """Input parameters for mathematical scenario calculation."""

    issue_price = serializers.DecimalField(
        max_digits=10, decimal_places=2, min_value=Decimal("0.01")
    )
    allotted_shares = serializers.IntegerField(min_value=1)
    hypothetical_listing_price = serializers.DecimalField(
        max_digits=10, decimal_places=2, min_value=Decimal("0.01")
    )
    estimated_transaction_cost_percent = serializers.DecimalField(
        max_digits=5,
        decimal_places=2,
        min_value=Decimal("0.00"),
        max_value=Decimal("10.00"),
        default=Decimal("0.25"),
    )


class ScenarioResponseSerializer(serializers.Serializer):
    """Output calculations for hypothetical listing scenario."""

    total_investment_inr = serializers.DecimalField(max_digits=14, decimal_places=2)
    hypothetical_gross_proceeds_inr = serializers.DecimalField(max_digits=14, decimal_places=2)
    estimated_transaction_costs_inr = serializers.DecimalField(max_digits=14, decimal_places=2)
    hypothetical_net_profit_or_loss_inr = serializers.DecimalField(max_digits=14, decimal_places=2)
    hypothetical_gain_or_loss_percent = serializers.DecimalField(max_digits=8, decimal_places=2)
    disclaimer = serializers.CharField()
