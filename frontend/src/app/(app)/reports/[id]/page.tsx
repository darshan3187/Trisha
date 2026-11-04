"use client";

import * as React from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { api, ApiException, ReportItem } from "@/lib/api";
import { STRINGS } from "@/lib/strings";
import {
  formatFinancialValue,
  calculateYoYGrowth,
  formatShares,
} from "@/lib/formatters";
import { calculateScenario, ScenarioResult } from "@/lib/calculator";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { Table, TableHeader, TableBody, TableRow, TableHead, TableCell } from "@/components/ui/Table";
import { Accordion, AccordionItem } from "@/components/ui/Accordion";
import { Tooltip } from "@/components/ui/Tooltip";
import { Skeleton } from "@/components/ui/Skeleton";
import { Input } from "@/components/ui/Input";
import { CitationDrawer } from "@/components/report/CitationDrawer";
import {
  AlertCircle,
  Sparkles,
  HelpCircle,
  Printer,
  ShieldAlert,
  ArrowLeft,
  Calculator,
  TrendingUp,
  TrendingDown,
} from "lucide-react";

interface FactorData {
  factor_id: string;
  name: string;
  band: string;
  reason?: string;
  reasons?: string[];
  pages?: number[];
  evidence_citations?: Array<{ page: number }>;
}

interface ValidationSummary {
  confidence_summary?: {
    errors?: number;
    error_count?: number;
    warnings?: number;
    warning_count?: number;
    info?: number;
    info_count?: number;
  };
  issues?: Array<{
    id?: string;
    code?: string;
    severity?: string;
    title?: string;
    message?: string;
    description?: string;
    page_number?: number;
    pages?: number[];
  }>;
}

interface PeerComparison {
  peer_pe_median?: number | string;
  page?: number;
  peers?: PeerData[];
  raw_peers?: PeerData[];
}

interface PeerData {
  name?: string;
  peer_name?: string;
  pe?: number | string;
  pe_ratio?: number | string;
  roe?: number | string;
  roe_percent?: number | string;
  debt_equity?: number | string;
  debt_to_equity?: number | string;
  revenue?: number | string;
  page?: number;
}

interface RedFlagData {
  id: string;
  severity: string;
  title: string;
  page_number?: number;
  explanation: string;
  evidence?: string | Array<{ page?: number; text?: string }>;
}

interface ThemeData {
  theme_title: string;
  summary: string;
  page_references?: number[];
}

interface MetricInputItem {
  field_name: string;
  raw_value?: unknown;
  normalized_value?: unknown;
  unit?: string;
  page?: number;
}

interface MetricResultShape {
  metric_id?: string;
  name?: string;
  value?: unknown;
  unit?: string;
  formula_id?: string;
  inputs_used?: MetricInputItem[];
  warnings?: string[];
  note?: string;
  page?: number;
}

interface SourcedField {
  value?: unknown;
  unit?: string;
  page?: number;
  status?: string;
  note?: string;
}

interface FiscalYearData {
  period: string;
  revenue_from_operations?: SourcedField;
  total_income?: SourcedField;
  profit_after_tax?: SourcedField;
  ebitda?: SourcedField;
  net_worth?: SourcedField;
  total_borrowings?: SourcedField;
  total_assets?: SourcedField;
  cash_flow_from_operations?: SourcedField;
  basic_eps?: SourcedField;
  diluted_eps?: SourcedField;
  nav_per_share?: SourcedField;
  ronw?: SourcedField;
}

interface ObjectOfIssueItemData {
  description?: SourcedField | string;
  amount?: SourcedField | number | string;
  percentage?: SourcedField | number | string;
  purpose?: string;
  amount_crore?: number | string;
  page?: number;
}

export default function ReportDetailPage() {
  const params = useParams();
  const reportId = params.id as string;

  const [report, setReport] = React.useState<ReportItem | null>(null);
  const [isLoading, setIsLoading] = React.useState(true);
  const [error, setError] = React.useState<string | null>(null);

  // Citation Drawer state
  const [drawerOpen, setDrawerOpen] = React.useState(false);
  const [activeCitation, setActiveCitation] = React.useState<{
    page: number;
    metric?: string;
    value?: string;
    quote?: string;
    tableHeading?: string;
  }>({ page: 1 });

  // Scenario Simulator state
  const [simIssuePrice, setSimIssuePrice] = React.useState<string>("100");
  const [simLotSize, setSimLotSize] = React.useState<string>("50");
  const [simLots, setSimLots] = React.useState<string>("1");
  const [simListingPrice, setSimListingPrice] = React.useState<string>("115");
  const [simResult, setSimResult] = React.useState<ScenarioResult | null>(null);

  React.useEffect(() => {
    let mounted = true;
    api.reports
      .get(reportId)
      .then((data) => {
        if (!mounted) return;
        setReport(data);
        setIsLoading(false);

        // Pre-fill simulator defaults if extracted from filing
        if (data.data?.metrics) {
          const val = (data.data.metrics as Record<string, unknown>).valuation as Record<string, unknown> | undefined;
          if (val) {
            const rawPrice = (val.issue_price as SourcedField)?.value ?? val.issue_price;
            const rawLot = (val.lot_size as SourcedField)?.value ?? val.lot_size;
            if (rawPrice && !isNaN(Number(rawPrice))) {
              setSimIssuePrice(String(rawPrice));
              setSimListingPrice(String(Math.round(Number(rawPrice) * 1.15)));
            }
            if (rawLot && !isNaN(Number(rawLot))) {
              setSimLotSize(String(rawLot));
            }
          }
        }
      })
      .catch((err) => {
        if (!mounted) return;
        setIsLoading(false);
        if (err instanceof ApiException) {
          setError(err.message);
        } else {
          setError("Unable to load report data.");
        }
      });

    return () => {
      mounted = false;
    };
  }, [reportId]);

  // Recalculate simulation scenario
  React.useEffect(() => {
    const res = calculateScenario({
      issuePrice: simIssuePrice,
      lotSize: simLotSize,
      allottedLots: simLots,
      hypotheticalListingPrice: simListingPrice,
    });
    setSimResult(res);
  }, [simIssuePrice, simLotSize, simLots, simListingPrice]);

  const openCitation = (
    page: number,
    metric?: string,
    value?: string,
    quote?: string,
    tableHeading?: string
  ) => {
    setActiveCitation({ page, metric, value, quote, tableHeading });
    setDrawerOpen(true);
  };

  if (isLoading) {
    return (
      <div className="max-w-7xl mx-auto space-y-6 py-6 px-4 sm:px-6">
        <Skeleton className="h-8 w-1/4" />
        <Skeleton className="h-28 w-full" />
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
          <Skeleton className="h-24 w-full" />
          <Skeleton className="h-24 w-full" />
          <Skeleton className="h-24 w-full" />
          <Skeleton className="h-24 w-full" />
          <Skeleton className="h-24 w-full" />
          <Skeleton className="h-24 w-full" />
        </div>
        <Skeleton className="h-64 w-full" />
      </div>
    );
  }

  if (error || !report) {
    return (
      <div className="max-w-3xl mx-auto py-16 px-4 text-center space-y-4">
        <div className="h-12 w-12 mx-auto rounded-full bg-concern-high-surface text-concern-high-text flex items-center justify-center">
          <AlertCircle className="h-6 w-6" />
        </div>
        <h2 className="text-xl font-bold text-text">Report Unavailable</h2>
        <p className="text-sm text-text-muted">{error || "Could not retrieve the requested report."}</p>
        <Link href="/reports">
          <Button variant="outline">Back to IPO Listings</Button>
        </Link>
      </div>
    );
  }

  const data = (report.data || {}) as Record<string, unknown>;
  const doc = (data.document || {}) as Record<string, unknown>;
  const validation = (data.validation || { confidence_summary: { error_count: 0, warning_count: 0, info_count: 0 }, issues: [] }) as ValidationSummary;
  const metrics = (data.metrics || {}) as Record<string, unknown>;
  const valuation = (metrics.valuation || {}) as Record<string, unknown>;
  const health = (metrics.financial_health || {}) as Record<string, unknown>;
  const structure = (metrics.issue_structure || {}) as Record<string, unknown>;
  const peerComparison = (metrics.peer_comparison || {}) as PeerComparison;
  const rawPeersList = (Array.isArray(peerComparison.peers)
    ? peerComparison.peers
    : Array.isArray((peerComparison as Record<string, unknown>).raw_peers)
    ? ((peerComparison as Record<string, unknown>).raw_peers as PeerData[])
    : []) as PeerData[];
  const peers = rawPeersList.filter((p) => {
    const pName = (p.name || p.peer_name || "").toLowerCase().trim();
    const cName = report.company_name.toLowerCase().trim();
    return pName && !pName.includes(cName) && !cName.includes(pName);
  });

  // Financial statements extracted multi-year
  const financialStatements = (Array.isArray(data.financial_statements)
    ? data.financial_statements
    : []) as FiscalYearData[];

  // Objects of Issue
  const objectsOfIssue = (data.objects_of_issue || {}) as Record<string, unknown>;
  const objectsItems: ObjectOfIssueItemData[] = Array.isArray(objectsOfIssue.items)
    ? (objectsOfIssue.items as ObjectOfIssueItemData[])
    : Array.isArray(metrics.use_of_funds)
    ? (metrics.use_of_funds as ObjectOfIssueItemData[])
    : Array.isArray(structure.category_shares)
    ? (structure.category_shares.map((c: Record<string, unknown>) => ({
        description: c.category as string,
        amount: c.amount_inr as string | number,
        percentage: c.share_percent as string | number,
        page: c.page as number,
      })))
    : [];

  const redFlags = (((data.red_flags as Record<string, unknown>) || {}).flags as RedFlagData[]) || [];
  const themes = (((data.llm_review as Record<string, unknown>) || {}).themes as ThemeData[]) || [];
  const scorecard = (data.scorecard || {}) as { summary_line?: string; factors?: FactorData[] };
  const isFactsOnly = report.scoring_mode === "facts_only";

  // Check if report is synthetic demo data
  const isSampleData =
    report.id.startsWith("rep_01j7sample") ||
    report.company_name.toLowerCase().includes("sample") ||
    Boolean(doc.sample_data);

  // 1. Dynamic Extraction of Quick Financial Overview figures
  const latestFy = financialStatements.length > 0 ? financialStatements[0] : null;
  const prevFy = financialStatements.length > 1 ? financialStatements[1] : null;

  // Revenue & Profit values formatted cleanly
  const revenueObj = formatFinancialValue(
    latestFy?.revenue_from_operations?.value,
    latestFy?.revenue_from_operations?.unit
  );
  const revenuePage = latestFy?.revenue_from_operations?.page;

  const patObj = formatFinancialValue(
    latestFy?.profit_after_tax?.value,
    latestFy?.profit_after_tax?.unit
  );
  const patPage = latestFy?.profit_after_tax?.page;

  // YoY Growth calculations
  const calcRevGrowth = calculateYoYGrowth(
    latestFy?.revenue_from_operations?.value,
    prevFy?.revenue_from_operations?.value
  );
  const healthRevGrowth = (health.revenue_growth_yoy as MetricResultShape)?.value;
  const revenueGrowth = calcRevGrowth.isAvailable
    ? calcRevGrowth
    : healthRevGrowth !== null && healthRevGrowth !== undefined && healthRevGrowth !== ""
    ? {
        formatted: `${Number(healthRevGrowth) >= 0 ? "+" : ""}${Number(healthRevGrowth).toFixed(1)}%`,
        isPositive: Number(healthRevGrowth) >= 0,
        growthNumber: Number(healthRevGrowth),
        isAvailable: true,
      }
    : calcRevGrowth;

  const calcPatGrowth = calculateYoYGrowth(
    latestFy?.profit_after_tax?.value,
    prevFy?.profit_after_tax?.value
  );
  const healthPatGrowth = (health.pat_growth_yoy as MetricResultShape)?.value;
  const patGrowth = calcPatGrowth.isAvailable
    ? calcPatGrowth
    : healthPatGrowth !== null && healthPatGrowth !== undefined && healthPatGrowth !== ""
    ? {
        formatted: `${Number(healthPatGrowth) >= 0 ? "+" : ""}${Number(healthPatGrowth).toFixed(1)}%`,
        isPositive: Number(healthPatGrowth) >= 0,
        growthNumber: Number(healthPatGrowth),
        isAvailable: true,
      }
    : calcPatGrowth;

  // Debt to Equity
  const deMetric = (health.debt_to_equity as MetricResultShape) || {};
  const deVal = deMetric.value;
  const deInputs = Array.isArray(deMetric.inputs_used) ? deMetric.inputs_used : [];
  const dePage = deInputs.find((i) => typeof i?.page === "number")?.page ?? deMetric.page;
  const deDisplay = deVal !== null && deVal !== undefined && deVal !== ""
    ? `${Number(deVal).toFixed(2)}x`
    : "Not available in the source";

  // P/E Ratio
  const peMetric = (valuation.pe_ratio_diluted ?? valuation.pe_diluted) as MetricResultShape || {};
  const peVal = peMetric.value;
  const peInputs = Array.isArray(peMetric.inputs_used) ? peMetric.inputs_used : [];
  const pePage = peInputs.find((i) => typeof i?.page === "number")?.page ?? peMetric.page;
  const peDisplay = peVal !== null && peVal !== undefined && peVal !== ""
    ? `${Number(peVal).toFixed(2)}x`
    : report.document_type === "DRHP"
    ? "To be determined in RHP"
    : "Not available in the source";

  // Issue Structure Details
  const getMetricVal = (m: unknown): unknown => {
    if (m === null || m === undefined) return null;
    if (typeof m === "object" && "value" in m) return (m as { value: unknown }).value;
    return m;
  };

  const freshPctVal = getMetricVal(structure.fresh_issue_share_percent ?? structure.fresh_issue_percent);
  const ofsPctVal = getMetricVal(structure.ofs_share_percent ?? structure.ofs_percent);
  const totalIssueSizeVal = getMetricVal(structure.issue_size_crore ?? structure.total_issue_size_crore);
  const freshCroreVal = getMetricVal(structure.fresh_issue_crore);
  const ofsCroreVal = getMetricVal(structure.ofs_crore);

  // Price band & lot size
  const rawPriceBand = (valuation.price_band as SourcedField)?.value ?? valuation.price_band;
  const priceBandDisplay = rawPriceBand
    ? String(rawPriceBand)
    : report.document_type === "DRHP"
    ? "Price band to be announced in RHP"
    : "Not available in the source";

  const rawLotSize = (valuation.lot_size as SourcedField)?.value ?? valuation.lot_size;
  const lotSizeDisplay = rawLotSize
    ? `${rawLotSize} Shares`
    : "To be announced with price band in RHP";

  // Fix: Data Quality Check consistency summary counts
  const errorCount =
    validation.confidence_summary?.error_count ??
    validation.confidence_summary?.errors ??
    0;
  const warningCount =
    validation.confidence_summary?.warning_count ??
    validation.confidence_summary?.warnings ??
    0;
  const infoCount =
    validation.confidence_summary?.info_count ??
    validation.confidence_summary?.info ??
    0;

  // Financial statements revenue calculation for visual comparison bars
  const validRevs = financialStatements
    .map((fy) => {
      const v = fy.revenue_from_operations?.value;
      const n = Number(v);
      return !isNaN(n) && v !== null && v !== undefined ? n : null;
    })
    .filter((n): n is number => n !== null);
  const maxRevenue = validRevs.length > 0 ? Math.max(...validRevs, 1) : 1;

  return (
    <div className="max-w-7xl mx-auto space-y-10 py-6 px-4 sm:px-6 lg:px-8 pb-20">
      {/* =========================================================================
          SECTION A: COMPANY HEADER
          ========================================================================= */}
      <section className="space-y-4 border-b border-border pb-6">
        <div className="flex items-center gap-2">
          <Link
            href="/reports"
            className="inline-flex items-center gap-1.5 text-xs text-text-muted hover:text-text transition-colors font-medium"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            <span>Back to IPO Listings</span>
          </Link>
        </div>

        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div className="space-y-2">
            <div className="flex flex-wrap items-center gap-2.5">
              <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-text">
                {report.company_name}
              </h1>
              <Badge variant="subtle" size="sm">
                {report.document_type === "DRHP" ? "DRHP • Under SEBI Review" : "RHP • Issue Open"}
              </Badge>
              {isSampleData && (
                <span className="rounded bg-amber-100 text-amber-900 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider">
                  {STRINGS.common.sampleDataBadge}
                </span>
              )}
            </div>

            <p className="text-xs sm:text-sm text-text-muted">
              {doc.page_count ? `${String(doc.page_count)} Pages Analyzed • ` : ""}
              Filing Digest SHA-256:{" "}
              <span className="font-mono text-[11px] text-text">
                {String(doc.document_id || report.document_id).substring(0, 16)}...
              </span>
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2 shrink-0">
            <Link href={`/planner/${report.document_id}`}>
              <Button variant="outline" size="sm" className="gap-1.5 text-xs">
                <Calculator className="h-3.5 w-3.5" />
                <span>Exit Rules</span>
              </Button>
            </Link>
            <Button
              variant="outline"
              size="sm"
              onClick={() => window.print()}
              className="gap-1.5 text-xs"
            >
              <Printer className="h-3.5 w-3.5" />
              <span className="hidden sm:inline">Print Report</span>
            </Button>
          </div>
        </div>

        {/* Header Metadata Ribbon */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-2">
          <div className="p-3 rounded-lg border border-border bg-surface-subtle text-xs">
            <span className="text-text-muted block text-[11px]">Proposed Exchanges</span>
            <span className="font-bold text-text mt-0.5 block">BSE & NSE (Main Board)</span>
          </div>

          <div className="p-3 rounded-lg border border-border bg-surface-subtle text-xs">
            <span className="text-text-muted block text-[11px]">Price Band</span>
            <span className="font-bold text-text mt-0.5 block truncate" title={priceBandDisplay}>
              {priceBandDisplay}
            </span>
          </div>

          <div className="p-3 rounded-lg border border-border bg-surface-subtle text-xs">
            <span className="text-text-muted block text-[11px]">Market Lot Size</span>
            <span className="font-bold text-text mt-0.5 block truncate" title={lotSizeDisplay}>
              {lotSizeDisplay}
            </span>
          </div>

          <div className="p-3 rounded-lg border border-border bg-surface-subtle text-xs">
            <span className="text-text-muted block text-[11px]">Issue Stage</span>
            <span className="font-bold text-text mt-0.5 block">
              {report.document_type === "DRHP" ? "Pre-Issue Filing (DRHP)" : "Red Herring Prospectus (RHP)"}
            </span>
          </div>
        </div>
      </section>

      {/* =========================================================================
          SECTION B: QUICK FINANCIAL OVERVIEW (Readable Cards)
          ========================================================================= */}
      <section className="space-y-4">
        <div>
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-bold uppercase tracking-wider text-text">
              Quick Financial Overview
            </h2>
            <span className="text-xs text-text-subtle">
              Verified from restated financial statements
            </span>
          </div>
          <p className="text-xs text-text-muted mt-0.5">
            Key metrics extracted from the official prospectus with source page citations.
          </p>
        </div>

        {financialStatements.length === 0 && (
          <div className="flex items-start gap-3 p-3.5 rounded-xl border border-border bg-surface-subtle text-xs text-text-muted">
            <AlertCircle className="h-4 w-4 text-primary shrink-0 mt-0.5" />
            <div>
              <span className="font-semibold text-text">Draft Prospectus Filing Notice:</span>
              <p className="mt-0.5 leading-relaxed">
                Restated multi-year financial statements were not provided in this preliminary filing draft. Extracted statement lines, growth rates, and valuation multiples will be populated when the final Red Herring Prospectus (RHP) is published.
              </p>
            </div>
          </div>
        )}

        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
          {/* Card 1: Revenue */}
          <Card className="p-3.5 space-y-1.5 shadow-subtle flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between">
                <span className="text-xs text-text-subtle font-medium">Revenue</span>
                <Tooltip content="Total revenue generated from core business operations during the reporting period.">
                  <HelpCircle className="h-3.5 w-3.5 text-text-subtle cursor-help" />
                </Tooltip>
              </div>
              <span className="text-base sm:text-lg font-extrabold text-text tabular-nums block mt-1">
                {revenueObj.formatted}
              </span>
              {revenueObj.secondaryNote && (
                <span className="text-[10px] text-text-subtle block">
                  {revenueObj.secondaryNote}
                </span>
              )}
            </div>
            <div className="flex items-center justify-between pt-1 border-t border-border/50 text-[10px]">
              <span className="text-text-muted">{latestFy ? latestFy.period : "Period N/A"}</span>
              {revenuePage && (
                <button
                  type="button"
                  onClick={() => openCitation(revenuePage, "Revenue from Operations", revenueObj.formatted, "Restated P&L")}
                  className="text-primary hover:underline font-semibold"
                >
                  P. {revenuePage}
                </button>
              )}
            </div>
          </Card>

          {/* Card 2: Profit After Tax */}
          <Card className="p-3.5 space-y-1.5 shadow-subtle flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between">
                <span className="text-xs text-text-subtle font-medium">Profit (PAT)</span>
                <Tooltip content="Net profit after all operating expenses, finance costs, depreciation, and corporate taxes.">
                  <HelpCircle className="h-3.5 w-3.5 text-text-subtle cursor-help" />
                </Tooltip>
              </div>
              <span className="text-base sm:text-lg font-extrabold text-text tabular-nums block mt-1">
                {patObj.formatted}
              </span>
              {patObj.secondaryNote && (
                <span className="text-[10px] text-text-subtle block">
                  {patObj.secondaryNote}
                </span>
              )}
            </div>
            <div className="flex items-center justify-between pt-1 border-t border-border/50 text-[10px]">
              <span className="text-text-muted">{latestFy ? latestFy.period : "Period N/A"}</span>
              {patPage && (
                <button
                  type="button"
                  onClick={() => openCitation(patPage, "Profit After Tax", patObj.formatted, "Restated P&L")}
                  className="text-primary hover:underline font-semibold"
                >
                  P. {patPage}
                </button>
              )}
            </div>
          </Card>

          {/* Card 3: Revenue Growth (YoY) */}
          <Card className="p-3.5 space-y-1.5 shadow-subtle flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between">
                <span className="text-xs text-text-subtle font-medium">Revenue Growth</span>
                <Tooltip content="Year-over-Year percentage change in revenue from operations between the two most recent fiscal periods.">
                  <HelpCircle className="h-3.5 w-3.5 text-text-subtle cursor-help" />
                </Tooltip>
              </div>
              <div className="flex items-center gap-1 mt-1">
                {revenueGrowth.isAvailable && revenueGrowth.isPositive !== null && (
                  revenueGrowth.isPositive ? (
                    <TrendingUp className="h-4 w-4 text-concern-low shrink-0" />
                  ) : (
                    <TrendingDown className="h-4 w-4 text-concern-high-text shrink-0" />
                  )
                )}
                <span
                  className={`text-base sm:text-lg font-extrabold tabular-nums ${
                    revenueGrowth.isAvailable && revenueGrowth.isPositive
                      ? "text-concern-low"
                      : revenueGrowth.isAvailable && !revenueGrowth.isPositive
                      ? "text-concern-high-text"
                      : "text-text"
                  }`}
                >
                  {revenueGrowth.formatted}
                </span>
              </div>
            </div>
            <div className="pt-1 border-t border-border/50 text-[10px] text-text-muted">
              {latestFy && prevFy ? `${prevFy.period} → ${latestFy.period}` : "Historical Period"}
            </div>
          </Card>

          {/* Card 4: Profit Growth (YoY) */}
          <Card className="p-3.5 space-y-1.5 shadow-subtle flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between">
                <span className="text-xs text-text-subtle font-medium">Profit Growth</span>
                <Tooltip content="Year-over-Year percentage change in Profit After Tax (PAT) between the two most recent fiscal periods.">
                  <HelpCircle className="h-3.5 w-3.5 text-text-subtle cursor-help" />
                </Tooltip>
              </div>
              <div className="flex items-center gap-1 mt-1">
                {patGrowth.isAvailable && patGrowth.isPositive !== null && (
                  patGrowth.isPositive ? (
                    <TrendingUp className="h-4 w-4 text-concern-low shrink-0" />
                  ) : (
                    <TrendingDown className="h-4 w-4 text-concern-high-text shrink-0" />
                  )
                )}
                <span
                  className={`text-base sm:text-lg font-extrabold tabular-nums ${
                    patGrowth.isAvailable && patGrowth.isPositive
                      ? "text-concern-low"
                      : patGrowth.isAvailable && !patGrowth.isPositive
                      ? "text-concern-high-text"
                      : "text-text"
                  }`}
                >
                  {patGrowth.formatted}
                </span>
              </div>
            </div>
            <div className="pt-1 border-t border-border/50 text-[10px] text-text-muted">
              {latestFy && prevFy ? `${prevFy.period} → ${latestFy.period}` : "Historical Period"}
            </div>
          </Card>

          {/* Card 5: Debt / Equity */}
          <Card className="p-3.5 space-y-1.5 shadow-subtle flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between">
                <span className="text-xs text-text-subtle font-medium">Debt / Equity</span>
                <Tooltip content={STRINGS.explainers.debtToEquity.definition}>
                  <HelpCircle className="h-3.5 w-3.5 text-text-subtle cursor-help" />
                </Tooltip>
              </div>
              <span className="text-base sm:text-lg font-extrabold text-text tabular-nums block mt-1">
                {deDisplay}
              </span>
            </div>
            <div className="flex items-center justify-between pt-1 border-t border-border/50 text-[10px]">
              <span className="text-text-muted">Balance Sheet</span>
              {dePage ? (
                <button
                  type="button"
                  onClick={() => openCitation(dePage, "Debt to Equity", deDisplay, "Capitalisation Statement")}
                  className="text-primary hover:underline font-semibold"
                >
                  P. {dePage}
                </button>
              ) : (
                <span className="text-text-subtle">N/A</span>
              )}
            </div>
          </Card>

          {/* Card 6: P/E Ratio */}
          <Card className="p-3.5 space-y-1.5 shadow-subtle flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between">
                <span className="text-xs text-text-subtle font-medium">P/E Ratio</span>
                <Tooltip content={STRINGS.explainers.peRatio.definition}>
                  <HelpCircle className="h-3.5 w-3.5 text-text-subtle cursor-help" />
                </Tooltip>
              </div>
              <span className="text-base sm:text-lg font-extrabold text-text tabular-nums block mt-1">
                {peDisplay}
              </span>
            </div>
            <div className="flex items-center justify-between pt-1 border-t border-border/50 text-[10px]">
              <span className="text-text-muted truncate">
                Med: {peerComparison.peer_pe_median ? `${peerComparison.peer_pe_median}x` : "N/A"}
              </span>
              {pePage ? (
                <button
                  type="button"
                  onClick={() => openCitation(pePage, "P/E Diluted", peDisplay, "Basis for Issue Price")}
                  className="text-primary hover:underline font-semibold"
                >
                  P. {pePage}
                </button>
              ) : (
                <span className="text-text-subtle">N/A</span>
              )}
            </div>
          </Card>
        </div>
      </section>

      {/* =========================================================================
          SECTION C: IPO DETAILS
          ========================================================================= */}
      <section className="space-y-4">
        <div>
          <h2 className="text-sm font-bold uppercase tracking-wider text-text">
            IPO Details
          </h2>
          <p className="text-xs text-text-muted mt-0.5">
            Key issue parameters including capital structure, share quotas, and listing terms.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <Card className="p-4 space-y-3">
            <h3 className="font-bold text-xs uppercase tracking-wider text-text-subtle">
              Issue Structure Breakdown
            </h3>
            <div className="space-y-2 text-xs">
              <div className="flex justify-between py-1.5 border-b border-border/60">
                <span className="text-text-muted">Fresh Issue</span>
                <span className="font-semibold text-text tabular-nums">
                  {freshPctVal !== null && freshPctVal !== undefined && freshPctVal !== ""
                    ? `${Number(freshPctVal).toFixed(1)}%`
                    : "Not available in the source"}{" "}
                  {freshCroreVal !== null && freshCroreVal !== undefined && freshCroreVal !== ""
                    ? `(₹${freshCroreVal} Cr)`
                    : ""}
                </span>
              </div>
              <div className="flex justify-between py-1.5 border-b border-border/60">
                <span className="text-text-muted">Offer for Sale (OFS)</span>
                <span className="font-semibold text-text tabular-nums">
                  {ofsPctVal !== null && ofsPctVal !== undefined && ofsPctVal !== ""
                    ? `${Number(ofsPctVal).toFixed(1)}%`
                    : "Not available in the source"}{" "}
                  {ofsCroreVal !== null && ofsCroreVal !== undefined && ofsCroreVal !== ""
                    ? `(₹${ofsCroreVal} Cr)`
                    : ""}
                </span>
              </div>
              <div className="flex justify-between py-1.5 border-b border-border/60">
                <span className="text-text-muted">Total Issue Size</span>
                <span className="font-semibold text-text tabular-nums">
                  {totalIssueSizeVal !== null && totalIssueSizeVal !== undefined && totalIssueSizeVal !== ""
                    ? `₹${totalIssueSizeVal} Cr`
                    : structure.total_shares
                    ? formatShares(structure.total_shares as number)
                    : "Not available in the source"}
                </span>
              </div>
              <div className="flex justify-between py-1.5">
                <span className="text-text-muted">Issue Structure Type</span>
                <span className="font-semibold text-text">100% Book Built Issue</span>
              </div>
            </div>
          </Card>

          <Card className="p-4 space-y-3">
            <h3 className="font-bold text-xs uppercase tracking-wider text-text-subtle">
              Offer Parameters & Pricing
            </h3>
            <div className="space-y-2 text-xs">
              <div className="flex justify-between py-1.5 border-b border-border/60">
                <span className="text-text-muted">Price Band per Share</span>
                <span className="font-semibold text-text">{priceBandDisplay}</span>
              </div>
              <div className="flex justify-between py-1.5 border-b border-border/60">
                <span className="text-text-muted">Minimum Lot Size</span>
                <span className="font-semibold text-text">{lotSizeDisplay}</span>
              </div>
              <div className="flex justify-between py-1.5 border-b border-border/60">
                <span className="text-text-muted">Face Value</span>
                <span className="font-semibold text-text">
                  {(valuation.face_value as SourcedField)?.value
                    ? `₹${(valuation.face_value as SourcedField).value} per share`
                    : "As disclosed in filing"}
                </span>
              </div>
              <div className="flex justify-between py-1.5">
                <span className="text-text-muted">Listing Venues</span>
                <span className="font-semibold text-text">BSE & NSE</span>
              </div>
            </div>
          </Card>
        </div>
      </section>

      {/* =========================================================================
          SECTION D: FINANCIAL PERFORMANCE
          ========================================================================= */}
      <section className="space-y-4">
        <div>
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-bold uppercase tracking-wider text-text">
              Financial Performance
            </h2>
            <Badge variant="subtle" size="sm">Ind AS Restated Statements</Badge>
          </div>
          <p className="text-xs text-text-muted mt-0.5">
            Multi-year restated financial statements with verified citations and thousands separators.
          </p>
        </div>

        {financialStatements.length === 0 ? (
          <div className="p-8 text-center rounded-xl border border-dashed border-border bg-surface text-xs text-text-muted space-y-2">
            <p className="font-semibold text-text">Financial statements were not available or extracted from this filing.</p>
            <p>Please review the Data Quality Check below for details on missing disclosure tables.</p>
          </div>
        ) : (
          <div className="space-y-6">
            {/* Visual Revenue Trajectory */}
            <Card className="p-5 space-y-4 shadow-subtle">
              <div className="flex items-center justify-between">
                <div>
                  <h3 className="font-bold text-xs uppercase tracking-wider text-text">
                    Historical Revenue Trajectory
                  </h3>
                  <span className="text-xs text-text-muted">
                    Progression across reported fiscal periods
                  </span>
                </div>
              </div>

              <div className="space-y-3 pt-1">
                {financialStatements.map((fy, idx) => {
                  const revVal = fy.revenue_from_operations?.value;
                  const revUnit = fy.revenue_from_operations?.unit;
                  const formatted = formatFinancialValue(revVal, revUnit);
                  const num = Number(revVal);
                  const isValid = !isNaN(num) && revVal !== null && revVal !== undefined;
                  const percentWidth = isValid && maxRevenue > 0
                    ? Math.min(100, Math.max(8, Math.round((num / maxRevenue) * 100)))
                    : 0;

                  const barColors = ["bg-primary", "bg-primary/75", "bg-primary/50", "bg-primary/30"];
                  const barColor = barColors[idx % barColors.length];

                  return (
                    <div key={fy.period || idx}>
                      <div className="flex justify-between text-xs mb-1">
                        <span className="text-text font-medium">{fy.period}</span>
                        <span className="font-bold tabular-nums">{formatted.formatted}</span>
                      </div>
                      <div className="h-3.5 w-full bg-surface-subtle rounded-full overflow-hidden border border-border">
                        <div
                          className={`h-full ${barColor} transition-all duration-300`}
                          style={{ width: `${percentWidth}%` }}
                        />
                      </div>
                    </div>
                  );
                })}
              </div>
            </Card>

            {/* Restated Financial Statements Table */}
            <div className="space-y-2">
              <div className="flex items-center justify-between text-xs text-text-muted">
                <span>Values reported with thousands separators in stated units.</span>
                <span>Click page numbers to inspect original PDF.</span>
              </div>

              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Financial Statements</TableHead>
                    {financialStatements.map((fy, idx) => (
                      <TableHead key={`${fy.period || "period"}-${idx}`}>{fy.period}</TableHead>
                    ))}
                    <TableHead>Evidence</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {/* Row 1: Revenue from Operations */}
                  <TableRow>
                    <TableCell className="font-medium">Revenue from Operations</TableCell>
                    {financialStatements.map((fy, idx) => {
                      const res = formatFinancialValue(
                        fy.revenue_from_operations?.value,
                        fy.revenue_from_operations?.unit
                      );
                      return (
                        <TableCell key={`${fy.period || "period"}-${idx}`} className="tabular-nums">
                          {res.formatted}
                        </TableCell>
                      );
                    })}
                    <TableCell>
                      {financialStatements[0]?.revenue_from_operations?.page ? (
                        <button
                          type="button"
                          onClick={() =>
                            openCitation(
                              financialStatements[0].revenue_from_operations!.page!,
                              "Revenue from Operations",
                              formatFinancialValue(
                                financialStatements[0].revenue_from_operations!.value,
                                financialStatements[0].revenue_from_operations!.unit
                              ).formatted,
                              "Restated P&L"
                            )
                          }
                          className="text-primary hover:underline font-mono text-xs font-semibold"
                        >
                          P. {financialStatements[0].revenue_from_operations!.page}
                        </button>
                      ) : (
                        <span className="text-xs text-text-subtle">N/A</span>
                      )}
                    </TableCell>
                  </TableRow>

                  {/* Row 2: Total Income */}
                  <TableRow>
                    <TableCell className="font-medium">Total Income</TableCell>
                    {financialStatements.map((fy, idx) => {
                      const res = formatFinancialValue(
                        fy.total_income?.value,
                        fy.total_income?.unit
                      );
                      return (
                        <TableCell key={`${fy.period || "period"}-${idx}`} className="tabular-nums">
                          {res.formatted}
                        </TableCell>
                      );
                    })}
                    <TableCell>
                      {financialStatements[0]?.total_income?.page ? (
                        <button
                          type="button"
                          onClick={() =>
                            openCitation(
                              financialStatements[0].total_income!.page!,
                              "Total Income",
                              formatFinancialValue(
                                financialStatements[0].total_income!.value,
                                financialStatements[0].total_income!.unit
                              ).formatted,
                              "Restated P&L"
                            )
                          }
                          className="text-primary hover:underline font-mono text-xs font-semibold"
                        >
                          P. {financialStatements[0].total_income!.page}
                        </button>
                      ) : (
                        <span className="text-xs text-text-subtle">N/A</span>
                      )}
                    </TableCell>
                  </TableRow>

                  {/* Row 3: Profit After Tax (PAT) */}
                  <TableRow>
                    <TableCell className="font-medium">Profit After Tax (PAT)</TableCell>
                    {financialStatements.map((fy, idx) => {
                      const res = formatFinancialValue(
                        fy.profit_after_tax?.value,
                        fy.profit_after_tax?.unit
                      );
                      return (
                        <TableCell key={`${fy.period || "period"}-${idx}`} className="tabular-nums">
                          {res.formatted}
                        </TableCell>
                      );
                    })}
                    <TableCell>
                      {financialStatements[0]?.profit_after_tax?.page ? (
                        <button
                          type="button"
                          onClick={() =>
                            openCitation(
                              financialStatements[0].profit_after_tax!.page!,
                              "PAT",
                              formatFinancialValue(
                                financialStatements[0].profit_after_tax!.value,
                                financialStatements[0].profit_after_tax!.unit
                              ).formatted,
                              "Restated P&L"
                            )
                          }
                          className="text-primary hover:underline font-mono text-xs font-semibold"
                        >
                          P. {financialStatements[0].profit_after_tax!.page}
                        </button>
                      ) : (
                        <span className="text-xs text-text-subtle">N/A</span>
                      )}
                    </TableCell>
                  </TableRow>

                  {/* Row 4: Cash Flow from Operations */}
                  <TableRow>
                    <TableCell className="font-medium">Cash Flow from Operations</TableCell>
                    {financialStatements.map((fy, idx) => {
                      const res = formatFinancialValue(
                        fy.cash_flow_from_operations?.value,
                        fy.cash_flow_from_operations?.unit
                      );
                      return (
                        <TableCell key={`${fy.period || "period"}-${idx}`} className="tabular-nums">
                          {res.formatted}
                        </TableCell>
                      );
                    })}
                    <TableCell>
                      {financialStatements[0]?.cash_flow_from_operations?.page ? (
                        <button
                          type="button"
                          onClick={() =>
                            openCitation(
                              financialStatements[0].cash_flow_from_operations!.page!,
                              "Cash Flow from Operations",
                              formatFinancialValue(
                                financialStatements[0].cash_flow_from_operations!.value,
                                financialStatements[0].cash_flow_from_operations!.unit
                              ).formatted,
                              "Cash Flow Statement"
                            )
                          }
                          className="text-primary hover:underline font-mono text-xs font-semibold"
                        >
                          P. {financialStatements[0].cash_flow_from_operations!.page}
                        </button>
                      ) : (
                        <span className="text-xs text-text-subtle">N/A</span>
                      )}
                    </TableCell>
                  </TableRow>

                  {/* Row 5: Total Assets */}
                  <TableRow>
                    <TableCell className="font-medium">Total Assets</TableCell>
                    {financialStatements.map((fy, idx) => {
                      const res = formatFinancialValue(
                        fy.total_assets?.value,
                        fy.total_assets?.unit
                      );
                      return (
                        <TableCell key={`${fy.period || "period"}-${idx}`} className="tabular-nums">
                          {res.formatted}
                        </TableCell>
                      );
                    })}
                    <TableCell>
                      {financialStatements[0]?.total_assets?.page ? (
                        <button
                          type="button"
                          onClick={() =>
                            openCitation(
                              financialStatements[0].total_assets!.page!,
                              "Total Assets",
                              formatFinancialValue(
                                financialStatements[0].total_assets!.value,
                                financialStatements[0].total_assets!.unit
                              ).formatted,
                              "Balance Sheet"
                            )
                          }
                          className="text-primary hover:underline font-mono text-xs font-semibold"
                        >
                          P. {financialStatements[0].total_assets!.page}
                        </button>
                      ) : (
                        <span className="text-xs text-text-subtle">N/A</span>
                      )}
                    </TableCell>
                  </TableRow>

                  {/* Row 6: Net Worth / Equity */}
                  <TableRow>
                    <TableCell className="font-medium">Net Worth / Total Equity</TableCell>
                    {financialStatements.map((fy, idx) => {
                      const res = formatFinancialValue(
                        fy.net_worth?.value,
                        fy.net_worth?.unit
                      );
                      return (
                        <TableCell key={`${fy.period || "period"}-${idx}`} className="tabular-nums">
                          {res.formatted}
                        </TableCell>
                      );
                    })}
                    <TableCell>
                      {financialStatements[0]?.net_worth?.page ? (
                        <button
                          type="button"
                          onClick={() =>
                            openCitation(
                              financialStatements[0].net_worth!.page!,
                              "Net Worth",
                              formatFinancialValue(
                                financialStatements[0].net_worth!.value,
                                financialStatements[0].net_worth!.unit
                              ).formatted,
                              "Balance Sheet"
                            )
                          }
                          className="text-primary hover:underline font-mono text-xs font-semibold"
                        >
                          P. {financialStatements[0].net_worth!.page}
                        </button>
                      ) : (
                        <span className="text-xs text-text-subtle">N/A</span>
                      )}
                    </TableCell>
                  </TableRow>

                  {/* Row 7: Total Borrowings */}
                  <TableRow>
                    <TableCell className="font-medium">Total Borrowings</TableCell>
                    {financialStatements.map((fy, idx) => {
                      const res = formatFinancialValue(
                        fy.total_borrowings?.value,
                        fy.total_borrowings?.unit
                      );
                      return (
                        <TableCell key={`${fy.period || "period"}-${idx}`} className="tabular-nums">
                          {res.formatted}
                        </TableCell>
                      );
                    })}
                    <TableCell>
                      {financialStatements[0]?.total_borrowings?.page ? (
                        <button
                          type="button"
                          onClick={() =>
                            openCitation(
                              financialStatements[0].total_borrowings!.page!,
                              "Total Borrowings",
                              formatFinancialValue(
                                financialStatements[0].total_borrowings!.value,
                                financialStatements[0].total_borrowings!.unit
                              ).formatted,
                              "Borrowings Statement"
                            )
                          }
                          className="text-primary hover:underline font-mono text-xs font-semibold"
                        >
                          P. {financialStatements[0].total_borrowings!.page}
                        </button>
                      ) : (
                        <span className="text-xs text-text-subtle">N/A</span>
                      )}
                    </TableCell>
                  </TableRow>

                  {/* Row 8: Diluted EPS */}
                  <TableRow>
                    <TableCell className="font-medium">Diluted EPS (₹)</TableCell>
                    {financialStatements.map((fy, idx) => {
                      const res = formatFinancialValue(
                        fy.diluted_eps?.value,
                        "Rupees",
                        { forceRupees: true, showPerShare: true }
                      );
                      return (
                        <TableCell key={`${fy.period || "period"}-${idx}`} className="tabular-nums">
                          {res.formatted}
                        </TableCell>
                      );
                    })}
                    <TableCell>
                      {financialStatements[0]?.diluted_eps?.page ? (
                        <button
                          type="button"
                          onClick={() =>
                            openCitation(
                              financialStatements[0].diluted_eps!.page!,
                              "Diluted EPS",
                              String(financialStatements[0].diluted_eps!.value || ""),
                              "Restated Statements"
                            )
                          }
                          className="text-primary hover:underline font-mono text-xs font-semibold"
                        >
                          P. {financialStatements[0].diluted_eps!.page}
                        </button>
                      ) : (
                        <span className="text-xs text-text-subtle">N/A</span>
                      )}
                    </TableCell>
                  </TableRow>
                </TableBody>
              </Table>
            </div>
          </div>
        )}
      </section>

      {/* =========================================================================
          SECTION E: VALUATION AND PEER COMPARISON
          ========================================================================= */}
      <section className="space-y-6">
        <div>
          <h2 className="text-sm font-bold uppercase tracking-wider text-text">
            Valuation and Peer Comparison
          </h2>
          <p className="text-xs text-text-muted mt-0.5">
            Transparent mathematical calculations and prospectus-disclosed listed peer multiples.
          </p>
        </div>

        {/* Plain English Explainers */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <Card className="p-4 space-y-2 text-xs">
            <span className="font-bold text-text text-sm">P/E Ratio Explained</span>
            <p className="text-text-muted leading-relaxed">
              Compares the share price against annual earnings per share. In a DRHP filing, the price band is not finalized yet, so P/E will be announced when the Red Herring Prospectus is issued.
            </p>
          </Card>

          <Card className="p-4 space-y-2 text-xs">
            <span className="font-bold text-text text-sm">Return on Net Worth (RoNW)</span>
            <p className="text-text-muted leading-relaxed">
              Measures how effectively the company generates net profits from the capital invested by equity shareholders. Higher ratios generally indicate capital efficiency.
            </p>
          </Card>

          <Card className="p-4 space-y-2 text-xs">
            <span className="font-bold text-text text-sm">Debt to Equity</span>
            <p className="text-text-muted leading-relaxed">
              Measures how much borrowed debt the company uses relative to shareholder equity. A lower ratio means the company is less reliant on external loans.
            </p>
          </Card>
        </div>

        {/* Expandable Formulas & Inputs */}
        <div className="space-y-3">
          <h3 className="font-bold text-xs uppercase tracking-wider text-text-subtle">
            Calculation Formulas and Verified Inputs
          </h3>

          <Accordion>
            <AccordionItem
              title={`P/E Ratio: ${peDisplay}`}
              defaultOpen={peVal !== null}
            >
              <div className="space-y-2 text-xs">
                <p className="text-text-muted">
                  Formula: <code className="bg-surface px-1.5 py-0.5 rounded border border-border">Issue Price per Share ÷ Restated Diluted EPS</code>
                </p>
                {peInputs.length > 0 ? (
                  <ul className="list-disc pl-5 text-text-muted space-y-1">
                    {peInputs.map((inp, idx) => (
                      <li key={idx}>
                        <span className="font-medium text-text">{inp.field_name.replace(/_/g, " ")}: </span>
                        {inp.raw_value != null || inp.normalized_value != null ? (
                          <span>{String(inp.raw_value ?? inp.normalized_value)} {inp.unit || ""}</span>
                        ) : (
                          <span className="italic">Price not determined in DRHP</span>
                        )}
                        {inp.page && <span className="text-text-subtle ml-1">(Page {inp.page})</span>}
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="text-text-subtle italic">Price not determined in DRHP (to be announced in RHP).</p>
                )}
                {pePage && (
                  <button
                    type="button"
                    onClick={() => openCitation(pePage, "Diluted EPS", peDisplay, "Basis for Issue Price")}
                    className="text-primary hover:underline font-semibold pt-1"
                  >
                    View Citation on Page {pePage}
                  </button>
                )}
              </div>
            </AccordionItem>

            <AccordionItem title={`Debt-to-Equity Ratio: ${deDisplay}`}>
              <div className="space-y-2 text-xs">
                <p className="text-text-muted">
                  Formula: <code className="bg-surface px-1.5 py-0.5 rounded border border-border">Total Borrowings ÷ Net Worth</code>
                </p>
                {deInputs.length > 0 ? (
                  <ul className="list-disc pl-5 text-text-muted space-y-1">
                    {deInputs.map((inp, idx) => (
                      <li key={idx}>
                        <span className="font-medium text-text">{inp.field_name.replace(/_/g, " ")}: </span>
                        {String(inp.raw_value ?? inp.normalized_value ?? "Not disclosed in filing summary")}
                        {inp.page && <span className="text-text-subtle ml-1">(Page {inp.page})</span>}
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="text-text-subtle italic">
                    Borrowings or net worth not disclosed in restated summary statements.
                  </p>
                )}
              </div>
            </AccordionItem>
          </Accordion>
        </div>

        {/* Disclosed Listed Peers Table */}
        <div className="space-y-2">
          <div className="flex items-center justify-between">
            <h3 className="font-bold text-xs uppercase tracking-wider text-text-subtle">
              Prospectus Listed Peer Comparison (Basis for Issue Price)
            </h3>
            {peerComparison.page && (
              <button
                type="button"
                onClick={() => openCitation(peerComparison.page!, "Peer Comparison", "Table", "Basis for Issue Price")}
                className="text-xs text-primary hover:underline font-semibold"
              >
                Inspect Source Page {peerComparison.page}
              </button>
            )}
          </div>

          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Company</TableHead>
                <TableHead>P/E Ratio</TableHead>
                <TableHead>Return on Net Worth</TableHead>
                <TableHead>Debt-to-Equity</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              <TableRow className="bg-surface-subtle/70 font-semibold">
                <TableCell className="text-primary">{report.company_name} (Issuer)</TableCell>
                <TableCell className="tabular-nums">{peDisplay}</TableCell>
                <TableCell className="tabular-nums">
                  {(() => {
                    const ronwVal =
                      latestFy?.ronw?.value ??
                      (health.return_on_equity_closing as MetricResultShape)?.value ??
                      (health.return_on_equity_average as MetricResultShape)?.value;
                    return ronwVal !== null && ronwVal !== undefined && ronwVal !== ""
                      ? `${Number(ronwVal).toFixed(2)}%`
                      : "Not available in the source";
                  })()}
                </TableCell>
                <TableCell className="tabular-nums">{deDisplay}</TableCell>
              </TableRow>
              {peers.length > 0 ? (
                peers.map((peer: PeerData, idx: number) => {
                  const peerName = peer.name || peer.peer_name || "Peer";
                  const peerPe = peer.pe ?? peer.pe_ratio;
                  const peerRoe = peer.roe ?? peer.roe_percent;
                  const peerDe = peer.debt_equity ?? peer.debt_to_equity;

                  return (
                    <TableRow key={`${peerName}-${idx}`}>
                      <TableCell className="font-medium">{peerName}</TableCell>
                      <TableCell className="tabular-nums">
                        {peerPe !== null && peerPe !== undefined && peerPe !== ""
                          ? `${Number(peerPe).toFixed(2)}x`
                          : "N/A"}
                      </TableCell>
                      <TableCell className="tabular-nums">
                        {peerRoe !== null && peerRoe !== undefined && peerRoe !== ""
                          ? `${Number(peerRoe).toFixed(2)}%`
                          : "N/A"}
                      </TableCell>
                      <TableCell className="tabular-nums">
                        {peerDe !== null && peerDe !== undefined && peerDe !== ""
                          ? `${Number(peerDe).toFixed(2)}x`
                          : "N/A"}
                      </TableCell>
                    </TableRow>
                  );
                })
              ) : (
                <TableRow>
                  <TableCell colSpan={4} className="text-center text-text-muted py-4">
                    No listed peers disclosed in this filing.
                  </TableCell>
                </TableRow>
              )}
            </TableBody>
          </Table>
        </div>
      </section>

      {/* =========================================================================
          SECTION F: RISKS AND USE OF PROCEEDS
          ========================================================================= */}
      <section className="space-y-6">
        <div>
          <h2 className="text-sm font-bold uppercase tracking-wider text-text">
            Risks and Use of Proceeds
          </h2>
          <p className="text-xs text-text-muted mt-0.5">
            How the company plans to deploy issue proceeds and codified risk factors identified in the filing.
          </p>
        </div>

        {/* How the Company Will Use the Money */}
        <div className="space-y-3">
          <h3 className="font-bold text-xs uppercase tracking-wider text-text-subtle">
            How the Company Will Use the Money
          </h3>

          {objectsItems.length === 0 ? (
            <div className="p-6 text-center rounded-xl border border-dashed border-border bg-surface text-xs text-text-muted">
              No itemized fund deployment schedule was extracted from this filing.
            </div>
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Planned Objective</TableHead>
                  <TableHead>Allocated Amount</TableHead>
                  <TableHead>Proportion</TableHead>
                  <TableHead>Evidence</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {objectsItems.map((item: ObjectOfIssueItemData, idx: number) => {
                  const purposeText =
                    (typeof item.description === "object" ? item.description?.value : item.description) ||
                    item.purpose ||
                    "General Corporate Purposes";

                  const rawAmt =
                    (typeof item.amount === "object" ? item.amount?.value : item.amount) ?? item.amount_crore;
                  const amtUnit =
                    (typeof item.amount === "object" ? item.amount?.unit : null) || "INR";

                  const formattedAmt = formatFinancialValue(rawAmt, amtUnit);

                  const pageCit =
                    item.page ??
                    (typeof item.amount === "object" ? item.amount?.page : undefined) ??
                    (typeof item.description === "object" ? item.description?.page : undefined);

                  return (
                    <TableRow key={idx}>
                      <TableCell className="font-medium">{String(purposeText)}</TableCell>
                      <TableCell className="tabular-nums">{formattedAmt.formatted}</TableCell>
                      <TableCell className="tabular-nums text-text-muted">
                        {(() => {
                          const rawPct =
                            typeof item.percentage === "object" && item.percentage !== null && "value" in item.percentage
                              ? (item.percentage as { value: unknown }).value
                              : item.percentage;
                          const pctNum = Number(rawPct);
                          if (rawPct !== null && rawPct !== undefined && rawPct !== "" && !isNaN(pctNum)) {
                            return `${pctNum.toFixed(1)}%`;
                          }
                          if (typeof rawPct === "string" && rawPct.trim() !== "") {
                            return rawPct;
                          }
                          return "As disclosed";
                        })()}
                      </TableCell>
                      <TableCell>
                        {pageCit ? (
                          <button
                            type="button"
                            onClick={() =>
                              openCitation(pageCit, String(purposeText), formattedAmt.formatted, "Objects of the Offer")
                            }
                            className="text-primary hover:underline font-mono text-xs font-semibold"
                          >
                            P. {pageCit}
                          </button>
                        ) : (
                          <span className="text-xs text-text-subtle">N/A</span>
                        )}
                      </TableCell>
                    </TableRow>
                  );
                })}
              </TableBody>
            </Table>
          )}
        </div>

        {/* Key Business Risks */}
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="font-bold text-xs uppercase tracking-wider text-text-subtle">
              Key Business Risks
            </h3>
            <Badge variant="subtle" size="sm">
              {redFlags.length} Rule-Based Checks Flagged
            </Badge>
          </div>

          {redFlags.length === 0 ? (
            <div className="p-6 text-center rounded-xl border border-dashed border-border bg-surface text-xs text-text-muted">
              No rule-based risk flags were triggered for this filing.
            </div>
          ) : (
            <div className="space-y-2.5">
              {redFlags.map((flag: RedFlagData, idx: number) => {
                const badgeVariant =
                  flag.severity === "high"
                    ? "concern-high"
                    : flag.severity === "moderate"
                    ? "concern-mod"
                    : "concern-neutral";

                const badgeLabel =
                  flag.severity === "high"
                    ? "HIGH ATTENTION"
                    : flag.severity === "moderate"
                    ? "MODERATE ATTENTION"
                    : "INFORMATIONAL";

                const evidenceText = Array.isArray(flag.evidence)
                  ? flag.evidence.map((e) => e.text || `Page ${e.page}`).join("; ")
                  : typeof flag.evidence === "string"
                  ? flag.evidence
                  : undefined;

                const firstPage =
                  flag.page_number ??
                  (Array.isArray(flag.evidence) && flag.evidence[0]?.page
                    ? flag.evidence[0].page
                    : undefined);

                return (
                  <div
                    key={`${flag.id || "flag"}-${idx}`}
                    className="p-4 rounded-xl border border-border bg-surface shadow-subtle space-y-2 text-xs"
                  >
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <Badge variant={badgeVariant} size="sm">
                          {badgeLabel}
                        </Badge>
                        <span className="font-bold text-text text-sm">{flag.title}</span>
                      </div>
                      {firstPage && (
                        <button
                          type="button"
                          onClick={() => openCitation(firstPage, flag.title, badgeLabel, evidenceText)}
                          className="text-primary hover:underline font-semibold font-mono"
                        >
                          Source P. {firstPage}
                        </button>
                      )}
                    </div>

                    <p className="text-text-muted leading-relaxed">
                      {flag.explanation}
                    </p>

                    {evidenceText && (
                      <div className="rounded bg-surface-subtle p-2 border border-border/60 text-[11px] font-mono text-text-subtle">
                        Evidence: {evidenceText}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}

          {/* Qualitative Risk Themes */}
          {themes.length > 0 && (
            <div className="pt-2 space-y-3">
              <div className="flex items-center gap-1.5 text-xs text-text-muted">
                <Sparkles className="h-3.5 w-3.5 text-primary" />
                <span>Thematic Risk Factors Synthesized from Prospectus Section II</span>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                {themes.map((theme: ThemeData, idx: number) => (
                  <Card key={idx} className="p-3.5 space-y-1.5 text-xs">
                    <h4 className="font-bold text-text">{theme.theme_title}</h4>
                    <p className="text-text-muted leading-relaxed">{theme.summary}</p>
                    {theme.page_references && theme.page_references.length > 0 && (
                      <div className="pt-1 flex items-center gap-1.5">
                        <span className="text-[10px] text-text-subtle">Cited Pages:</span>
                        {theme.page_references.map((pg: number, pIdx: number) => (
                          <button
                            key={`${pg}-${pIdx}`}
                            type="button"
                            onClick={() => openCitation(pg, theme.theme_title, undefined, theme.summary)}
                            className="text-[11px] font-mono px-1.5 py-0.5 rounded bg-surface border border-border text-primary hover:underline font-semibold"
                          >
                            P. {pg}
                          </button>
                        ))}
                      </div>
                    )}
                  </Card>
                ))}
              </div>
            </div>
          )}
        </div>
      </section>

      {/* =========================================================================
          SECTION G: SOURCES, METHODOLOGY & DATA QUALITY CHECK
          ========================================================================= */}
      <section className="space-y-4">
        <div>
          <h2 className="text-sm font-bold uppercase tracking-wider text-text">
            Sources and Methodology
          </h2>
          <p className="text-xs text-text-muted mt-0.5">
            Deterministic data quality verification and statutory investment notice.
          </p>
        </div>

        {/* Five-Factor Qualitative Scorecard (when scoring mode is full) */}
        {!isFactsOnly && scorecard.factors && scorecard.factors.length > 0 && (
          <Card className="p-5 space-y-4 shadow-subtle">
            <div>
              <div className="flex items-center justify-between">
                <h3 className="font-bold text-sm text-text">Five-Factor Qualitative Scorecard</h3>
                <span className="text-[11px] text-text-subtle">Categorical bands only</span>
              </div>
              <p className="text-xs text-text-muted mt-1 leading-relaxed">
                {scorecard.summary_line || STRINGS.report.noOverallRatingNote}
              </p>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-5 gap-3 pt-1">
              {scorecard.factors.map((f: FactorData, fIdx: number) => {
                const bandVariant =
                  f.band === "lower_concern"
                    ? "concern-low"
                    : f.band === "moderate_concern"
                    ? "concern-mod"
                    : f.band === "higher_concern"
                    ? "concern-high"
                    : "concern-neutral";

                const bandLabel =
                  f.band === "lower_concern"
                    ? "LOWER CONCERN"
                    : f.band === "moderate_concern"
                    ? "MODERATE"
                    : f.band === "higher_concern"
                    ? "HIGHER CONCERN"
                    : "INSUFFICIENT DATA";

                return (
                  <div key={`${f.factor_id || "factor"}-${fIdx}`} className="p-3 rounded-lg border border-border bg-surface-subtle text-xs space-y-2">
                    <span className="font-semibold text-text block truncate">{f.name}</span>
                    <Badge variant={bandVariant} size="sm">
                      {bandLabel}
                    </Badge>
                    <p className="text-[11px] text-text-muted line-clamp-3 leading-relaxed">
                      {f.reason}
                    </p>
                    {f.pages && f.pages.length > 0 && (
                      <button
                        type="button"
                        onClick={() => openCitation(f.pages ? f.pages[0] : 1, f.name, bandLabel, f.reason)}
                        className="text-[10px] text-primary hover:underline font-semibold block pt-1"
                      >
                        Source P. {f.pages.join(", ")}
                      </button>
                    )}
                  </div>
                );
              })}
            </div>
          </Card>
        )}

        {/* Data Quality Check */}
        <Card className="p-5 space-y-3 shadow-subtle">
          <div className="flex items-center justify-between border-b border-border pb-3">
            <div className="flex items-center gap-2">
              <ShieldAlert className="h-4 w-4 text-concern-low" />
              <h3 className="font-bold text-sm text-text">Data Quality Check</h3>
            </div>
            <div className="flex items-center gap-2 text-xs">
              <Badge variant={errorCount === 0 ? "concern-low" : "concern-high"} size="sm">
                {errorCount} {errorCount === 1 ? "Error" : "Errors"}
              </Badge>
              <Badge variant="subtle" size="sm">
                {warningCount} Warnings
              </Badge>
              <Badge variant="subtle" size="sm">
                {infoCount} Info Checks
              </Badge>
            </div>
          </div>

          <p className="text-xs text-text-muted leading-relaxed">
            {errorCount === 0
              ? "All balance sheet line items, capitalisation statements, and issue equations reconciled without mathematical anomalies."
              : `${errorCount} mathematical or disclosure consistency check${errorCount === 1 ? "" : "s"} flagged in filing disclosures.`}
          </p>

          {validation.issues && validation.issues.length > 0 && (
            <div className="space-y-2 pt-1">
              {validation.issues.map((iss, idx) => (
                <div
                  key={idx}
                  className="p-3 rounded-lg border border-border bg-surface-subtle text-xs flex items-center justify-between"
                >
                  <div>
                    <span className="font-semibold text-text">{iss.title || iss.id || iss.code}</span>
                    <span className="text-text-muted ml-2">{iss.message || iss.description}</span>
                  </div>
                  {iss.page_number && (
                    <button
                      type="button"
                      onClick={() => openCitation(iss.page_number!, iss.title || "Quality Check", undefined, iss.message || iss.description)}
                      className="text-primary hover:underline font-mono text-[11px] font-semibold shrink-0"
                    >
                      P. {iss.page_number}
                    </button>
                  )}
                </div>
              ))}
            </div>
          )}
        </Card>

        {/* Pre-Listing Exit Scenario Simulator */}
        <Card className="p-5 space-y-4 shadow-subtle">
          <div className="flex items-center justify-between border-b border-border pb-3">
            <div className="flex items-center gap-2">
              <Calculator className="h-4 w-4 text-primary" />
              <div>
                <h3 className="font-bold text-sm text-text">Pre-Listing Scenario Simulator</h3>
                <span className="text-xs text-text-muted">Simulate personal pre-listing exit scenarios based on your own rules</span>
              </div>
            </div>
            <Link href={`/planner/${report.document_id}`}>
              <Button variant="outline" size="sm" className="gap-1 text-xs">
                <span>Save Rule in Planner</span>
              </Button>
            </Link>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <div>
              <label className="text-[11px] font-medium text-text-muted block mb-1">Issue Price (₹)</label>
              <Input
                type="number"
                value={simIssuePrice}
                onChange={(e) => setSimIssuePrice(e.target.value)}
                placeholder="100"
                className="text-xs"
              />
            </div>
            <div>
              <label className="text-[11px] font-medium text-text-muted block mb-1">Lot Size (Shares)</label>
              <Input
                type="number"
                value={simLotSize}
                onChange={(e) => setSimLotSize(e.target.value)}
                placeholder="50"
                className="text-xs"
              />
            </div>
            <div>
              <label className="text-[11px] font-medium text-text-muted block mb-1">Allotted Lots</label>
              <Input
                type="number"
                value={simLots}
                onChange={(e) => setSimLots(e.target.value)}
                placeholder="1"
                className="text-xs"
              />
            </div>
            <div>
              <label className="text-[11px] font-medium text-text-muted block mb-1">Hypothetical Price (₹)</label>
              <Input
                type="number"
                value={simListingPrice}
                onChange={(e) => setSimListingPrice(e.target.value)}
                placeholder="115"
                className="text-xs"
              />
            </div>
          </div>

          {simResult && simResult.totalShares > 0 && (
            <div className="p-4 rounded-xl border border-border bg-surface-subtle grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
              <div>
                <span className="text-text-muted text-[11px] block">Total Investment</span>
                <span className="font-bold text-text text-sm">₹{simResult.totalInvestmentINR.toLocaleString("en-IN")}</span>
              </div>
              <div>
                <span className="text-text-muted text-[11px] block">Gross Proceeds</span>
                <span className="font-bold text-text text-sm">₹{simResult.hypotheticalGrossProceedsINR.toLocaleString("en-IN")}</span>
              </div>
              <div>
                <span className="text-text-muted text-[11px] block">Hypothetical Net P&L</span>
                <span
                  className={`font-bold text-sm ${
                    simResult.isPositive ? "text-concern-low" : "text-concern-high-text"
                  }`}
                >
                  {simResult.isPositive ? "+" : ""}₹{simResult.hypotheticalNetProfitOrLossINR.toLocaleString("en-IN")}
                </span>
              </div>
              <div>
                <span className="text-text-muted text-[11px] block">Gain / Loss</span>
                <span
                  className={`font-bold text-sm ${
                    simResult.isPositive ? "text-concern-low" : "text-concern-high-text"
                  }`}
                >
                  {simResult.isPositive ? "+" : ""}{simResult.hypotheticalGainOrLossPercent.toFixed(1)}%
                </span>
              </div>
            </div>
          )}

          <p className="text-[11px] text-text-subtle italic">
            Hypothetical scenario calculation for personal planning. Not a return prediction or price target.
          </p>
        </Card>

        {/* Statutory Disclosures & AI Transparency */}
        <div className="rounded-2xl border border-border bg-surface p-6 space-y-3 text-xs">
          <div className="flex items-center gap-2 text-text font-bold text-sm">
            <ShieldAlert className="h-4 w-4 text-concern-low shrink-0" />
            <span>Statutory Investment Notice & AI Transparency Disclosure</span>
          </div>
          <p className="text-text-muted leading-relaxed">
            {STRINGS.disclaimers.reportFooter}
          </p>
          <p className="text-text-subtle text-[11px] pt-1">
            {STRINGS.disclaimers.aiTransparency}
          </p>
        </div>
      </section>

      {/* =========================================================================
          INTERACTIVE CITATION DRAWER
          ========================================================================= */}
      <CitationDrawer
        isOpen={drawerOpen}
        onClose={() => setDrawerOpen(false)}
        reportId={report.id}
        documentId={report.document_id}
        pageNumber={activeCitation.page}
        metricName={activeCitation.metric}
        citedValue={activeCitation.value}
        verbatimQuote={activeCitation.quote}
        tableHeading={activeCitation.tableHeading}
      />
    </div>
  );
}
