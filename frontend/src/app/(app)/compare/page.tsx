"use client";

import * as React from "react";
import { api, ReportItem } from "@/lib/api";
import { STRINGS } from "@/lib/strings";
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Table, TableHeader, TableBody, TableRow, TableHead, TableCell } from "@/components/ui/Table";
import { Toast } from "@/components/ui/Toast";
import { Scale, Check } from "lucide-react";

interface ComparisonRow {
  metric: string;
  values?: Record<string, string | number>;
}

interface CompanyComparisonItem {
  document_id: string;
  company_name?: string;
  valuation?: {
    pe_ratio_diluted?: number | string | null;
  };
  financial_health?: {
    debt_to_equity?: number | string | null;
    roe_percent?: number | string | null;
  };
  issue_structure?: {
    fresh_issue_share_percent?: number | string | null;
  };
  red_flags?: {
    high_attention?: number;
    high?: number;
  };
}

function getMetricValue(report: ReportItem, path: string[]): string | undefined {
  let curr: unknown = report.data;
  for (const seg of path) {
    if (!curr || typeof curr !== "object") return undefined;
    curr = (curr as Record<string, unknown>)[seg];
  }
  if (curr && typeof curr === "object" && "value" in curr) {
    const v = (curr as Record<string, unknown>).value;
    return v !== undefined && v !== null ? String(v) : undefined;
  }
  return curr !== undefined && curr !== null ? String(curr) : undefined;
}

export default function ComparePage() {
  const [reports, setReports] = React.useState<ReportItem[]>([]);
  const [selectedDocIds, setSelectedDocIds] = React.useState<string[]>([]);
  const [comparisonData, setComparisonData] = React.useState<ComparisonRow[] | null>(null);
  const [isLoading, setIsLoading] = React.useState(true);
  const [isComparing, setIsComparing] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);

  React.useEffect(() => {
    api.reports
      .list()
      .then((res) => {
        const list = res.results || [];
        setReports(list);
        // Pre-select first 2 reports if available
        if (list.length >= 2) {
          const initialIds = [list[0].document_id, list[1].document_id];
          setSelectedDocIds(initialIds);
          loadComparison(initialIds);
        }
        setIsLoading(false);
      })
      .catch(() => {
        setIsLoading(false);
      });
  }, []);

  const loadComparison = async (ids: string[]) => {
    if (ids.length < 2) {
      setComparisonData(null);
      return;
    }
    setError(null);
    setIsComparing(true);
    try {
      const res = await api.reports.compare(ids);
      const resAny = res as Record<string, unknown>;
      if (Array.isArray(resAny.matrix) && resAny.matrix.length > 0) {
        setComparisonData(resAny.matrix as ComparisonRow[]);
      } else if (Array.isArray(res.comparison) && res.comparison.length > 0) {
        const first = res.comparison[0] as Record<string, unknown>;
        if (first && typeof first.metric === "string") {
          setComparisonData(res.comparison as unknown as ComparisonRow[]);
        } else {
          const items = res.comparison as unknown as CompanyComparisonItem[];
          const rows: ComparisonRow[] = [
            {
              metric: "P/E Multiple (Diluted)",
              values: Object.fromEntries(
                items.map((it) => [
                  it.document_id,
                  it.valuation?.pe_ratio_diluted != null
                    ? `${it.valuation.pe_ratio_diluted}x`
                    : STRINGS.common.notAvailable,
                ])
              ),
            },
            {
              metric: "Debt-to-Equity",
              values: Object.fromEntries(
                items.map((it) => [
                  it.document_id,
                  it.financial_health?.debt_to_equity != null
                    ? String(it.financial_health.debt_to_equity)
                    : STRINGS.common.notAvailable,
                ])
              ),
            },
            {
              metric: "Return on Equity (ROE)",
              values: Object.fromEntries(
                items.map((it) => [
                  it.document_id,
                  it.financial_health?.roe_percent != null
                    ? `${it.financial_health.roe_percent}%`
                    : STRINGS.common.notAvailable,
                ])
              ),
            },
            {
              metric: "Fresh Issue Share",
              values: Object.fromEntries(
                items.map((it) => [
                  it.document_id,
                  it.issue_structure?.fresh_issue_share_percent != null
                    ? `${it.issue_structure.fresh_issue_share_percent}%`
                    : STRINGS.common.notAvailable,
                ])
              ),
            },
            {
              metric: "High Attention Flags",
              values: Object.fromEntries(
                items.map((it) => [
                  it.document_id,
                  `${it.red_flags?.high_attention ?? it.red_flags?.high ?? 0} flags`,
                ])
              ),
            },
          ];
          setComparisonData(rows);
        }
      } else {
        setComparisonData(null);
      }
    } catch {
      setError("Unable to generate comparison matrix.");
    } finally {
      setIsComparing(false);
    }
  };

  const handleToggleDoc = (docId: string) => {
    let updated: string[];
    if (selectedDocIds.includes(docId)) {
      updated = selectedDocIds.filter((id) => id !== docId);
    } else {
      if (selectedDocIds.length >= 3) {
        setError("You can compare a maximum of 3 prospectuses simultaneously.");
        return;
      }
      updated = [...selectedDocIds, docId];
    }
    setSelectedDocIds(updated);
    if (updated.length >= 2) {
      loadComparison(updated);
    } else {
      setComparisonData(null);
    }
  };

  const selectedReports = reports.filter((r) =>
    selectedDocIds.includes(r.document_id)
  );

  return (
    <div className="max-w-7xl mx-auto space-y-8">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-text">
          {STRINGS.compare.title}
        </h1>
        <p className="text-xs sm:text-sm text-text-muted mt-1">
          {STRINGS.compare.subtitle}
        </p>
      </div>

      {error && (
        <Toast type="warning" title="Comparison Notice" message={error} />
      )}

      {/* Report Selection Drawer / Cards */}
      <Card className="shadow-subtle">
        <CardHeader>
          <div className="flex items-center justify-between">
            <CardTitle className="text-sm font-semibold">
              Select Prospectuses to Compare (2 to 3)
            </CardTitle>
            <Badge variant="subtle">{selectedDocIds.length} / 3 Selected</Badge>
          </div>
          <CardDescription className="text-xs">
            Choose filings to align financial ratios and risk metrics side-by-side.
          </CardDescription>
        </CardHeader>

        <CardContent>
          {isLoading ? (
            <p className="text-xs text-text-muted py-4 text-center">Loading prospectuses...</p>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3">
            {reports.map((report) => {
              const isSelected = selectedDocIds.includes(report.document_id);
              return (
                <div
                  key={report.id}
                  onClick={() => handleToggleDoc(report.document_id)}
                  className={`p-3.5 rounded-xl border cursor-pointer transition-all flex items-start justify-between gap-3 text-xs ${
                    isSelected
                      ? "border-primary bg-surface-subtle shadow-sm"
                      : "border-border bg-surface hover:bg-surface-subtle/40"
                  }`}
                >
                  <div className="space-y-1 min-w-0">
                    <div className="flex items-center gap-2">
                      <Badge variant="outline" size="sm">
                        {report.document_type}
                      </Badge>
                      <span className="font-bold text-text truncate">
                        {report.company_name}
                      </span>
                    </div>
                    <p className="text-[11px] text-text-muted truncate">
                      SHA: {report.document_id.substring(0, 12)}...
                    </p>
                  </div>

                  <div
                    className={`h-5 w-5 rounded-md border flex items-center justify-center shrink-0 ${
                      isSelected
                        ? "bg-primary border-primary text-primary-foreground"
                        : "border-border bg-surface"
                    }`}
                  >
                    {isSelected && <Check className="h-3.5 w-3.5" />}
                  </div>
                </div>
              );
            })}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Side-by-Side Comparison Matrix */}
      {selectedDocIds.length < 2 ? (
        <Card className="p-12 text-center space-y-3">
          <Scale className="h-10 w-10 text-text-subtle mx-auto" />
          <h3 className="text-base font-semibold text-text">Select at Least Two Filings</h3>
          <p className="text-xs text-text-muted max-w-sm mx-auto">
            {STRINGS.compare.emptyCompare}
          </p>
        </Card>
      ) : isComparing ? (
        <Card className="p-12 text-center text-xs text-text-muted animate-pulse">
          Generating standardized comparison matrix...
        </Card>
      ) : (
        <div className="space-y-4">
          <div className="rounded-xl border border-border bg-surface overflow-hidden shadow-subtle">
            <div className="overflow-x-auto">
              <Table>
                <TableHeader>
                  <TableRow className="bg-surface-subtle">
                    <TableHead className="w-1/4 font-bold text-text">
                      {STRINGS.compare.metricColumn}
                    </TableHead>
                    {selectedReports.map((r) => (
                      <TableHead key={r.document_id} className="font-bold text-text">
                        <div>
                          <span>{r.company_name}</span>
                          <span className="block text-[10px] font-normal text-text-subtle">
                            {r.document_type} • Mode: {r.scoring_mode}
                          </span>
                        </div>
                      </TableHead>
                    ))}
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {comparisonData && comparisonData.length > 0 ? (
                    comparisonData.map((row: ComparisonRow, idx: number) => (
                      <TableRow key={idx}>
                        <TableCell className="font-semibold text-xs text-text">
                          {row.metric}
                        </TableCell>
                        {selectedReports.map((r) => (
                          <TableCell
                            key={r.document_id}
                            className="text-xs tabular-nums text-text font-medium"
                          >
                            {row.values?.[r.document_id] || STRINGS.common.notAvailable}
                          </TableCell>
                        ))}
                      </TableRow>
                    ))
                  ) : (
                    // Default standardized rows if comparison response is empty
                    <>
                      <TableRow>
                        <TableCell className="font-semibold text-xs text-text">
                          P/E Multiple (Diluted)
                        </TableCell>
                        {selectedReports.map((r) => {
                          const pe = getMetricValue(r, ["metrics", "valuation", "pe_diluted"]);
                          return (
                            <TableCell key={r.document_id} className="text-xs tabular-nums">
                              {pe ? `${pe}x` : STRINGS.common.notAvailable}
                            </TableCell>
                          );
                        })}
                      </TableRow>
                      <TableRow>
                        <TableCell className="font-semibold text-xs text-text">
                          Debt-to-Equity
                        </TableCell>
                        {selectedReports.map((r) => {
                          const de = getMetricValue(r, ["metrics", "financial_health", "debt_to_equity"]);
                          return (
                            <TableCell key={r.document_id} className="text-xs tabular-nums">
                              {de || STRINGS.common.notAvailable}
                            </TableCell>
                          );
                        })}
                      </TableRow>
                      <TableRow>
                        <TableCell className="font-semibold text-xs text-text">
                          Return on Equity (ROE)
                        </TableCell>
                        {selectedReports.map((r) => {
                          const roe = getMetricValue(r, ["metrics", "financial_health", "roe_closing"]);
                          return (
                            <TableCell key={r.document_id} className="text-xs tabular-nums">
                              {roe || STRINGS.common.notAvailable}
                            </TableCell>
                          );
                        })}
                      </TableRow>
                      <TableRow>
                        <TableCell className="font-semibold text-xs text-text">
                          Fresh Issue Share
                        </TableCell>
                        {selectedReports.map((r) => {
                          const fresh = getMetricValue(r, ["metrics", "issue_structure", "fresh_issue_percent"]);
                          return (
                            <TableCell key={r.document_id} className="text-xs tabular-nums">
                              {fresh || STRINGS.common.notAvailable}
                            </TableCell>
                          );
                        })}
                      </TableRow>
                    </>
                  )}
                </TableBody>
              </Table>
            </div>
          </div>

          <p className="text-[11px] text-text-subtle text-center">
            Standardized metrics are extracted directly from official filings. No ranking verdicts or subjective scores are assigned.
          </p>
        </div>
      )}
    </div>
  );
}
