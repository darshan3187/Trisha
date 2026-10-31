"""Views for analysis orchestration, status tracking, reports, citations, and comparisons."""

from django.db.models import Q
from django.http import Http404
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsOwner, IsOwnerOrPublic
from apps.documents.models import Document
from apps.documents.quotas import check_user_concurrency

from .models import AnalysisJob, JobStatus, Report
from .serializers import (
    AnalysisJobSerializer,
    CompareRequestSerializer,
    ReportDetailSerializer,
    ReportListSerializer,
    StartAnalysisSerializer,
)
from .tasks import process_analysis_job


@extend_schema(request=StartAnalysisSerializer, responses={202: AnalysisJobSerializer})
class StartAnalysisView(APIView):
    """Initiate asynchronous pipeline analysis on an uploaded document (idempotent)."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, document_id):
        try:
            doc = Document.objects.get(pk=document_id)
        except Document.DoesNotExist as e:
            raise Http404("Document not found.") from e

        # Ownership verification
        if doc.owner != request.user and request.user.role != "admin":
            return Response(
                {"detail": "You do not have permission to analyze this document."},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = StartAnalysisSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        scoring_mode = serializer.validated_data.get("scoring_mode", "facts_only")

        # Idempotency check: If an active job is already queued or running, return it
        active_job = doc.jobs.filter(status__in=[JobStatus.QUEUED, JobStatus.RUNNING]).first()
        if active_job:
            return Response(
                {
                    "message": "Analysis is already in progress for this document.",
                    "job": AnalysisJobSerializer(active_job).data,
                },
                status=status.HTTP_200_OK,
            )

        check_user_concurrency(request.user)

        job = AnalysisJob.objects.create(
            document=doc,
            status=JobStatus.QUEUED,
            stage_progress={"queued": "done"},
        )

        # Trigger background Celery execution (or synchronous if eager mode is active)
        process_analysis_job.delay(str(job.id), scoring_mode=scoring_mode)
        job.refresh_from_db()

        return Response(
            {
                "message": "Analysis job queued successfully.",
                "job": AnalysisJobSerializer(job).data,
            },
            status=status.HTTP_202_ACCEPTED,
        )


class JobStatusView(generics.RetrieveAPIView):
    """Retrieve current per-stage status of an analysis job."""

    permission_classes = [permissions.IsAuthenticated, IsOwner]
    serializer_class = AnalysisJobSerializer
    queryset = AnalysisJob.objects.all()

    def get_object(self):
        job = super().get_object()
        # Verify ownership through the document owner
        if job.document.owner != self.request.user and self.request.user.role != "admin":
            raise Http404("Job not found.")
        return job


@extend_schema(request=None, responses={200: AnalysisJobSerializer})
class RetryJobView(APIView):
    """Retry a failed analysis job."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        try:
            job = AnalysisJob.objects.select_related("document").get(pk=pk)
        except AnalysisJob.DoesNotExist as e:
            raise Http404("Job not found.") from e

        if job.document.owner != request.user and request.user.role != "admin":
            return Response(
                {"detail": "You do not have permission to retry this job."},
                status=status.HTTP_403_FORBIDDEN,
            )

        job.status = JobStatus.QUEUED
        job.error_code = ""
        job.error_message = ""
        job.save(update_fields=["status", "error_code", "error_message", "updated_at"])

        process_analysis_job.delay(str(job.id))
        job.refresh_from_db()

        return Response(
            {
                "message": "Job re-queued successfully.",
                "job": AnalysisJobSerializer(job).data,
            },
            status=status.HTTP_200_OK,
        )


class ReportListView(generics.ListAPIView):
    """List analyzed prospectus reports accessible to the user (own reports + pre-loaded public)."""

    permission_classes = [permissions.IsAuthenticated]
    serializer_class = ReportListSerializer

    def get_queryset(self):
        user = self.request.user
        return Report.objects.filter(
            Q(document__owner=user) | Q(document__visibility="public")
        ).order_by("-created_at")


class ReportDetailView(generics.RetrieveAPIView):
    """Retrieve full structured report.json with disclaimer and citation keys."""

    permission_classes = [permissions.IsAuthenticated, IsOwnerOrPublic]
    serializer_class = ReportDetailSerializer
    queryset = Report.objects.all()

    def get_object(self):
        report = super().get_object()
        doc = report.document
        if (
            doc.visibility != "public"
            and doc.owner != self.request.user
            and self.request.user.role != "admin"
        ):
            raise Http404("Report not found.")
        return report


@extend_schema(
    parameters=[OpenApiParameter("page", int, OpenApiParameter.QUERY, required=True)],
    responses={200: dict},
)
class CitationsLookupView(APIView):
    """Retrieve all metrics, flags, and qualitative themes that cite a specific page number."""

    permission_classes = [permissions.IsAuthenticated, IsOwnerOrPublic]

    def get(self, request, pk):
        try:
            report = Report.objects.select_related("document").get(pk=pk)
        except Report.DoesNotExist as e:
            raise Http404("Report not found.") from e

        doc = report.document
        if (
            doc.visibility != "public"
            and doc.owner != request.user
            and request.user.role != "admin"
        ):
            raise Http404("Report not found.")

        page_str = request.query_params.get("page")
        if not page_str or not page_str.isdigit():
            return Response(
                {"detail": "Query parameter 'page' is required and must be an integer."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        target_page = int(page_str)

        data = report.data
        results: list[dict] = []

        # 1. Search red flags
        for f in data.get("red_flags", {}).get("flags", []):
            for ev in f.get("evidence", []):
                if ev.get("page") == target_page:
                    results.append(
                        {
                            "category": "red_flag",
                            "id": f.get("id"),
                            "title": f.get("title"),
                            "severity": f.get("severity"),
                            "description": f.get("explanation"),
                        }
                    )

        # 2. Search LLM themes
        for th in data.get("llm_review", {}).get("themes", []):
            if target_page in th.get("page_references", []):
                results.append(
                    {
                        "category": "risk_theme",
                        "title": th.get("theme_title"),
                        "summary": th.get("summary"),
                        "headings": th.get("supporting_headings", []),
                    }
                )

        return Response(
            {
                "document_id": str(doc.id),
                "page": target_page,
                "matches_count": len(results),
                "citations": results,
            },
            status=status.HTTP_200_OK,
        )


@extend_schema(request=CompareRequestSerializer, responses={200: dict})
class CompareView(APIView):
    """Side-by-side comparative analysis of 2 to 3 analyzed prospectuses."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        """List summary table of all accessible reports for selection in comparison UI."""
        reports = Report.objects.filter(
            Q(document__owner=request.user) | Q(document__visibility="public")
        ).order_by("-created_at")
        serializer = ReportListSerializer(reports, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request):
        """Build side-by-side comparison matrix for 2 or 3 selected reports."""
        serializer = CompareRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        doc_ids = serializer.validated_data["document_ids"]

        reports = Report.objects.filter(document__id__in=doc_ids).filter(
            Q(document__owner=request.user) | Q(document__visibility="public")
        )

        if reports.count() != len(doc_ids):
            return Response(
                {"detail": "One or more requested documents were not found or access was denied."},
                status=status.HTTP_404_NOT_FOUND,
            )

        items = []
        for r in reports:
            doc = r.document
            data = r.data
            metrics = data.get("metrics", {})
            val = metrics.get("valuation", {})
            hlth = metrics.get("financial_health", {})
            struct = metrics.get("issue_structure", {})
            flags = data.get("red_flags", {}).get("counts", {})

            items.append(
                {
                    "document_id": str(doc.id),
                    "company_name": doc.company_name
                    or data.get("document", {}).get("company_name", ""),
                    "document_type": doc.document_type,
                    "scoring_mode": r.scoring_mode,
                    "valuation": {
                        "pe_ratio_diluted": val.get("pe_ratio_diluted", {}).get("value"),
                        "pb_ratio_stated": val.get("pb_ratio_stated_nav", {}).get("value"),
                        "implied_market_cap_inr": val.get("implied_market_cap", {}).get("value"),
                    },
                    "financial_health": {
                        "debt_to_equity": hlth.get("debt_to_equity", {}).get("value"),
                        "roe_percent": hlth.get("return_on_equity_closing", {}).get("value"),
                        "net_profit_margin_percent": hlth.get("net_profit_margin", {}).get("value"),
                    },
                    "issue_structure": {
                        "fresh_issue_share_percent": struct.get(
                            "fresh_issue_share_percent", {}
                        ).get("value"),
                        "ofs_share_percent": struct.get("ofs_share_percent", {}).get("value"),
                        "gcp_share_percent": struct.get("gcp_share_percent", {}).get("value"),
                    },
                    "red_flags": flags,
                }
            )

        return Response({"comparison": items}, status=status.HTTP_200_OK)
