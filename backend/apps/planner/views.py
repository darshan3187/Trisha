"""Views for exit plan management and mathematical scenario calculations."""

from decimal import Decimal

from drf_spectacular.utils import extend_schema
from ipo_pipeline.compliance.wording_guard import WordingGuard
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsOwner

from .models import ExitPlan
from .serializers import (
    ExitPlanSerializer,
    ScenarioRequestSerializer,
    ScenarioResponseSerializer,
)

guard = WordingGuard()


class ExitPlanListCreateView(generics.ListCreateAPIView):
    """List user's exit plans or create a new exit plan for an analyzed document."""

    permission_classes = [permissions.IsAuthenticated]
    serializer_class = ExitPlanSerializer

    def get_queryset(self):
        return ExitPlan.objects.filter(user=self.request.user).order_by("-created_at")


class ExitPlanDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, or delete a specific exit plan."""

    permission_classes = [permissions.IsAuthenticated, IsOwner]
    serializer_class = ExitPlanSerializer

    def get_queryset(self):
        return ExitPlan.objects.filter(user=self.request.user)


@extend_schema(request=ScenarioRequestSerializer, responses={200: ScenarioResponseSerializer})
class ScenarioCalculationView(APIView):
    """Pure mathematical scenario calculation using exact Decimal arithmetic (no storage)."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = ScenarioRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        issue_price: Decimal = data["issue_price"]
        shares: Decimal = Decimal(str(data["allotted_shares"]))
        listing_price: Decimal = data["hypothetical_listing_price"]
        cost_pct: Decimal = data["estimated_transaction_cost_percent"]

        # Exact decimal calculations
        total_investment = issue_price * shares
        gross_proceeds = listing_price * shares
        cost_rate = cost_pct / Decimal("100")
        costs = (total_investment + gross_proceeds) * cost_rate
        net_pnl = gross_proceeds - total_investment - costs
        gain_percent = ((listing_price - issue_price) / issue_price) * Decimal("100")

        disclaimer_text = (
            "Hypothetical simulation for illustrative educational analysis only. "
            "Past performance does not indicate future outcomes."
        )
        safe_disclaimer, _ = guard.sanitize_text(disclaimer_text)

        payload = {
            "total_investment_inr": round(total_investment, 2),
            "hypothetical_gross_proceeds_inr": round(gross_proceeds, 2),
            "estimated_transaction_costs_inr": round(costs, 2),
            "hypothetical_net_profit_or_loss_inr": round(net_pnl, 2),
            "hypothetical_gain_or_loss_percent": round(gain_percent, 2),
            "disclaimer": safe_disclaimer,
        }

        resp_serializer = ScenarioResponseSerializer(payload)
        return Response(resp_serializer.data, status=status.HTTP_200_OK)
