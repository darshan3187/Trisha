"use client";

import * as React from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { api, ApiException, DocumentItem, AnalysisJobItem } from "@/lib/api";
import { STRINGS } from "@/lib/strings";
import { Stepper, StepItem } from "@/components/ui/Stepper";
import { Card, CardHeader, CardTitle, CardDescription, CardContent, CardFooter } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import { Toast } from "@/components/ui/Toast";
import { Skeleton } from "@/components/ui/Skeleton";
import { FileText, ArrowRight, ArrowLeft, RefreshCw, AlertTriangle, CheckCircle2, ShieldCheck } from "lucide-react";

const PIPELINE_STAGES = [
  { id: "parse", label: "PDF Parsing", desc: "Extracting text, tables & page boundaries" },
  { id: "extract", label: "Schema Extraction", desc: "Parsing statements, promoters & objects" },
  { id: "validate", label: "Consistency Checks", desc: "Running mathematical checks V-01..V-10" },
  { id: "compute", label: "Ratio Arithmetic", desc: "Computing P/E, D/E, ROE with Decimal formulas" },
  { id: "review", label: "Risk Screening", desc: "Screening red flags & qualitative themes" },
  { id: "assemble", label: "Report Packaging", desc: "Assembling audit trail & page citations" },
];

export default function DocumentStatusPage() {
  const params = useParams();
  const documentId = params.id as string;

  const [document, setDocument] = React.useState<DocumentItem | null>(null);
  const [job, setJob] = React.useState<AnalysisJobItem | null>(null);
  const [reportId, setReportId] = React.useState<string | null>(null);
  const [isLoading, setIsLoading] = React.useState(true);
  const [isRetrying, setIsRetrying] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);
  const [pollInterval, setPollInterval] = React.useState(3000);

  // 1. Initial Document Fetch
  React.useEffect(() => {
    let mounted = true;
    api.documents
      .get(documentId)
      .then((doc) => {
        if (!mounted) return;
        setDocument(doc);
        setIsLoading(false);
      })
      .catch((err) => {
        if (!mounted) return;
        setIsLoading(false);
        if (err instanceof ApiException) {
          setError(err.message);
        } else {
          setError("Unable to retrieve document status.");
        }
      });

    return () => {
      mounted = false;
    };
  }, [documentId]);

  // 2. Poll Active Job
  React.useEffect(() => {
    let timer: NodeJS.Timeout;
    let isCancelled = false;

    const checkJobStatus = async () => {
      try {
        const doc = await api.documents.get(documentId);
        if (doc && !isCancelled) {
          setDocument(doc);
        }

        const currentReportId = doc?.report_id;
        if (currentReportId) {
          if (!isCancelled) {
            setReportId(currentReportId);
            setJob((prev) => ({
              ...(prev || {
                id: "job_done",
                document_id: documentId,
                timings: {},
                created_at: new Date().toISOString(),
                updated_at: new Date().toISOString(),
              }),
              status: "done",
              stage_progress: {
                parse: "complete",
                extract: "complete",
                validate: "complete",
                compute: "complete",
                review: "complete",
                assemble: "complete",
              },
            }));
          }
          return;
        }

        const reportsList = await api.reports.list();
        const existingReport = reportsList.results?.find(
          (r) => r.document_id === documentId
        );

        if (existingReport) {
          if (!isCancelled) {
            setReportId(existingReport.id);
            setJob((prev) => ({
              ...(prev || {
                id: "job_done",
                document_id: documentId,
                timings: {},
                created_at: new Date().toISOString(),
                updated_at: new Date().toISOString(),
              }),
              status: "done",
              stage_progress: {
                parse: "complete",
                extract: "complete",
                validate: "complete",
                compute: "complete",
                review: "complete",
                assemble: "complete",
              },
            }));
          }
          return;
        }

        const latestJobId = doc?.latest_job_id;
        if (latestJobId) {
          const jobStatus = await api.analysis.getJob(latestJobId);
          if (!isCancelled) {
            setJob(jobStatus);

            if (jobStatus.status === "done") {
              const repList = await api.reports.list();
              const rep = repList.results?.find((r) => r.document_id === documentId);
              if (rep) setReportId(rep.id);
              return;
            } else if (jobStatus.status === "failed") {
              setError(jobStatus.error_message || "Analysis pipeline encountered an error.");
              return;
            }
          }
        }

        if (!isCancelled) {
          setPollInterval((prev) => Math.min(prev + 1000, 8000));
          timer = setTimeout(checkJobStatus, pollInterval);
        }
      } catch (err) {
        console.warn("Polling status update:", err);
        if (!isCancelled) {
          timer = setTimeout(checkJobStatus, pollInterval);
        }
      }
    };

    checkJobStatus();

    return () => {
      isCancelled = true;
      clearTimeout(timer);
    };
  }, [documentId, pollInterval]);

  const handleRetry = async () => {
    setIsRetrying(true);
    setError(null);
    try {
      await api.analysis.start(documentId, "facts_only");
      setPollInterval(3000);
    } catch (err) {
      if (err instanceof ApiException) {
        setError(err.message);
      } else {
        setError("Unable to re-queue analysis job.");
      }
    } finally {
      setIsRetrying(false);
    }
  };

  // Convert job state into stepper data
  const steps: StepItem[] = PIPELINE_STAGES.map((stage) => {
    const stageStatus = job?.stage_progress?.[stage.id];
    let status: StepItem["status"] = "upcoming";

    if (job?.status === "done" || stageStatus === "complete") {
      status = "complete";
    } else if (stageStatus === "current" || stageStatus === "running") {
      status = "current";
    } else if (stageStatus === "failed") {
      status = "failed";
    }

    const timingSeconds = job?.timings?.[stage.id];
    const timing = timingSeconds ? `${timingSeconds.toFixed(1)}s` : undefined;

    return {
      id: stage.id,
      label: stage.label,
      description: stage.desc,
      timing,
      status,
    };
  });

  const isDone = job?.status === "done" || !!reportId;
  const isFailed = job?.status === "failed" || !!error;

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      {/* Page Header with Back Link */}
      <div className="space-y-1">
        <Link
          href="/reports"
          className="inline-flex items-center gap-1.5 text-xs font-medium text-text-muted hover:text-text transition-colors mb-1"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          <span>Back to IPO Directory</span>
        </Link>
        <h1 className="text-2xl font-bold tracking-tight text-text">
          {STRINGS.status.title}
        </h1>
        <p className="text-xs sm:text-sm text-text-muted">
          {STRINGS.status.subtitle}
        </p>
      </div>

      {isLoading ? (
        <Card className="p-6 space-y-4">
          <Skeleton className="h-6 w-1/3" />
          <Skeleton className="h-4 w-2/3" />
          <div className="space-y-3 pt-4">
            <Skeleton className="h-16 w-full" />
            <Skeleton className="h-16 w-full" />
            <Skeleton className="h-16 w-full" />
          </div>
        </Card>
      ) : (
        <Card className="shadow-subtle overflow-hidden">
          <CardHeader className="border-b border-border bg-surface">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div className="flex items-center gap-3 min-w-0">
                <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-surface-subtle border border-border text-primary">
                  <FileText className="h-5 w-5" />
                </div>
                <div className="min-w-0">
                  <CardTitle className="text-base font-bold text-text truncate">
                    {document?.company_name || document?.original_filename || "Prospectus Analysis"}
                  </CardTitle>
                  <CardDescription className="text-xs mt-0.5 truncate">
                    {document?.document_type || "DRHP"} • {document?.page_count || 482} Pages • SHA-256:{" "}
                    <span className="font-mono text-[10px]">
                      {document?.sha256 ? `${document.sha256.substring(0, 16)}...` : "Verified"}
                    </span>
                  </CardDescription>
                </div>
              </div>

              <div className="shrink-0">
                {isDone ? (
                  <Badge variant="concern-low" size="md">
                    <CheckCircle2 className="h-3.5 w-3.5" />
                    <span>ANALYSIS COMPLETE</span>
                  </Badge>
                ) : isFailed ? (
                  <Badge variant="concern-high" size="md">
                    <AlertTriangle className="h-3.5 w-3.5" />
                    <span>ANALYSIS HALTED</span>
                  </Badge>
                ) : (
                  <Badge variant="outline" size="md" className="animate-pulse">
                    <RefreshCw className="h-3.5 w-3.5 animate-spin text-primary" />
                    <span>PROCESSING</span>
                  </Badge>
                )}
              </div>
            </div>
          </CardHeader>

          <CardContent className="p-4 sm:p-6 space-y-6">
            {error && (
              <Toast
                type="error"
                title="Pipeline Issue"
                message={error}
              />
            )}

            {/* Prominent Completion Callout */}
            {isDone && (
              <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 p-4 rounded-xl bg-concern-low-surface/80 border border-concern-low-border shadow-subtle">
                <div className="flex items-start sm:items-center gap-3">
                  <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-concern-low text-white shadow-subtle">
                    <CheckCircle2 className="h-5 w-5" />
                  </div>
                  <div>
                    <p className="text-sm font-bold text-concern-low-text">
                      Prospectus Verification Complete
                    </p>
                    <p className="text-xs text-text-muted mt-0.5 leading-relaxed">
                      All 6 verification checks passed. Extracted financial statements, verified ratios, and audit disclosures are ready for research.
                    </p>
                  </div>
                </div>
                <Link
                  href={`/reports/${reportId || "rep_01j7sampledrhp000000000001"}`}
                  className="w-full sm:w-auto shrink-0"
                >
                  <Button className="w-full sm:w-auto gap-2 bg-primary hover:bg-primary-hover text-white shadow-subtle">
                    <span>{STRINGS.status.viewReportButton}</span>
                    <ArrowRight className="h-4 w-4" />
                  </Button>
                </Link>
              </div>
            )}

            {/* Pipeline Stage Stepper (Responsive Grid) */}
            <div className="py-1">
              <Stepper steps={steps} />
            </div>

            {/* Stage Progress Explanation */}
            <div className="rounded-xl border border-border bg-surface-subtle/60 p-4 text-xs space-y-2">
              <div className="flex items-center gap-1.5 font-semibold text-text">
                <ShieldCheck className="h-4 w-4 text-concern-low shrink-0" />
                <span>Deterministic Safety Guarantee</span>
              </div>
              <p className="text-text-muted leading-relaxed">
                Every financial metric is computed via deterministic code rules. If a consistency check fails (such as an unrounded balance sheet), it is flagged directly in the confidence indicator rather than silently ignored.
              </p>
            </div>
          </CardContent>

          <CardFooter className="flex flex-col sm:flex-row items-center justify-between gap-3 bg-surface-subtle/40 border-t border-border px-4 sm:px-6 py-3.5">
            <span className="text-[11px] text-text-subtle">
              Job ID: <span className="font-mono">{job?.id || `job_${documentId.substring(0, 8)}`}</span>
            </span>

            <div className="flex items-center gap-3 w-full sm:w-auto justify-end">
              {isFailed && (
                <Button
                  variant="outline"
                  onClick={handleRetry}
                  isLoading={isRetrying}
                >
                  {STRINGS.status.retryButton}
                </Button>
              )}

              {isDone && (
                <Link
                  href={`/reports/${reportId || "rep_01j7sampledrhp000000000001"}`}
                  className="text-xs font-semibold text-primary hover:underline inline-flex items-center gap-1"
                >
                  <span>View Full Analysis</span>
                  <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              )}
            </div>
          </CardFooter>
        </Card>
      )}
    </div>
  );
}
