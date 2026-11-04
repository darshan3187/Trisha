"use client";

import * as React from "react";
import Link from "next/link";
import { api, ReportItem } from "@/lib/api";
import { Badge } from "@/components/ui/Badge";
import { Input } from "@/components/ui/Input";
import {
  Search,
  ArrowRight,
  ShieldAlert,
  Calendar,
  FileCheck2,
} from "lucide-react";

interface IpoListingsProps {
  initialLimit?: number;
  showTitle?: boolean;
}

export const IpoListings: React.FC<IpoListingsProps> = ({
  initialLimit,
  showTitle = true,
}) => {
  const [reports, setReports] = React.useState<ReportItem[]>([]);
  const [searchTerm, setSearchTerm] = React.useState("");
  const [selectedFilter, setSelectedFilter] = React.useState<"ALL" | "RHP" | "DRHP">("ALL");
  const [sortBy, setSortBy] = React.useState<"date" | "name">("date");
  const [isLoading, setIsLoading] = React.useState(true);

  React.useEffect(() => {
    let isMounted = true;
    api.reports
      .list()
      .then((res) => {
        if (isMounted) {
          setReports(res.results || []);
          setIsLoading(false);
        }
      })
      .catch(() => {
        if (isMounted) setIsLoading(false);
      });
    return () => {
      isMounted = false;
    };
  }, []);

  const filteredReports = React.useMemo(() => {
    return reports
      .filter((r) => {
        const query = searchTerm.toLowerCase().trim();
        const matchesQuery =
          !query ||
          r.company_name.toLowerCase().includes(query) ||
          r.document_type.toLowerCase().includes(query);
        const matchesType =
          selectedFilter === "ALL" || r.document_type === selectedFilter;
        return matchesQuery && matchesType;
      })
      .sort((a, b) => {
        if (sortBy === "name") {
          return a.company_name.localeCompare(b.company_name);
        }
        return new Date(b.created_at).getTime() - new Date(a.created_at).getTime();
      });
  }, [reports, searchTerm, selectedFilter, sortBy]);

  const displayedReports = initialLimit
    ? filteredReports.slice(0, initialLimit)
    : filteredReports;

  // Compute live dataset stats
  const totalAnalyzed = reports.length;
  const rhpCount = reports.filter((r) => r.document_type === "RHP").length;
  const drhpCount = reports.filter((r) => r.document_type === "DRHP").length;

  return (
    <div className="space-y-6">
      {showTitle && (
        <div className="flex flex-col sm:flex-row items-start sm:items-end justify-between gap-4 border-b border-border/80 pb-4">
          <div>
            <div className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded bg-primary/10 text-primary text-[11px] font-semibold tracking-wide uppercase mb-1.5">
              <span>Official Regulatory Filings</span>
            </div>
            <h2 className="text-2xl font-bold tracking-tight text-text">
              IPO Prospectus Directory & Screener
            </h2>
            <p className="text-xs sm:text-sm text-text-muted mt-0.5">
              Browse analyzed DRHPs and RHPs with deterministic financial ratios and verified page citations.
            </p>
          </div>

          <div className="flex items-center gap-3 text-xs text-text-muted shrink-0">
            <span className="font-semibold text-text tabular-nums">{totalAnalyzed}</span> Filings Total
            <span className="text-border">•</span>
            <span className="text-primary font-medium tabular-nums">{rhpCount}</span> RHP Issues
            <span className="text-border">•</span>
            <span className="text-text-muted font-medium tabular-nums">{drhpCount}</span> DRHP Drafts
          </div>
        </div>
      )}

      {/* Screener Search & Filters */}
      <div className="flex flex-col md:flex-row gap-3 items-stretch md:items-center justify-between">
        <div className="relative flex-1 max-w-md">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-text-subtle" />
          <Input
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            placeholder="Search company or issuer name..."
            className="pl-9 text-xs h-9 bg-surface"
          />
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="inline-flex rounded-lg border border-border p-0.5 bg-surface-subtle text-xs">
            {(["ALL", "RHP", "DRHP"] as const).map((filter) => (
              <button
                key={filter}
                type="button"
                onClick={() => setSelectedFilter(filter)}
                className={`px-3 py-1 rounded-md font-medium transition-colors ${
                  selectedFilter === filter
                    ? "bg-surface text-text shadow-subtle font-semibold"
                    : "text-text-muted hover:text-text"
                }`}
              >
                {filter === "ALL" ? "All Filings" : filter === "RHP" ? "RHP (Open/Closed)" : "DRHP (Upcoming)"}
              </button>
            ))}
          </div>

          <select
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value as "date" | "name")}
            className="h-8 rounded-md border border-border bg-surface px-2.5 text-xs text-text focus:outline-none focus:ring-1 focus:ring-primary"
            aria-label="Sort filings"
          >
            <option value="date">Newest Filings</option>
            <option value="name">Company Name (A–Z)</option>
          </select>
        </div>
      </div>

      {/* Directory Grid */}
      {isLoading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {[1, 2, 3].map((n) => (
            <div
              key={n}
              className="h-48 rounded-xl border border-border bg-surface p-5 animate-pulse space-y-3"
            >
              <div className="h-4 w-20 bg-surface-subtle rounded" />
              <div className="h-6 w-3/4 bg-surface-subtle rounded" />
              <div className="h-4 w-1/2 bg-surface-subtle rounded" />
              <div className="pt-4 border-t border-border/60 flex justify-between">
                <div className="h-4 w-16 bg-surface-subtle rounded" />
                <div className="h-4 w-24 bg-surface-subtle rounded" />
              </div>
            </div>
          ))}
        </div>
      ) : displayedReports.length === 0 ? (
        <div className="rounded-2xl border border-border bg-surface p-12 text-center space-y-3">
          <FileCheck2 className="h-10 w-10 text-text-subtle mx-auto" />
          <h3 className="text-base font-semibold text-text">No IPO Filings Found</h3>
          <p className="text-xs text-text-muted max-w-sm mx-auto">
            {searchTerm
              ? `No filings matching "${searchTerm}". Try adjusting your keywords or clearing filters.`
              : "No prospectus reports have been analyzed yet. Upload any DRHP/RHP PDF to start research."}
          </p>
          <div className="pt-2">
            <Link
              href="/upload"
              className="inline-flex h-9 items-center justify-center rounded-md bg-primary px-4 text-xs font-semibold text-primary-foreground hover:bg-primary-hover shadow-subtle transition-colors gap-1.5"
            >
              <span>Upload Prospectus PDF</span>
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {displayedReports.map((report) => {
            const data = (report.data || {}) as Record<string, unknown>;
            const metrics = (data.metrics || {}) as Record<string, Record<string, { value?: unknown }>>;
            const val = metrics.valuation || {};
            const hlth = metrics.financial_health || {};
            const redFlags = ((data.red_flags as Record<string, unknown>)?.flags || []) as unknown[];

            // Extract revenue from multi-year statements if present
            const statements = (data.financial_statements || []) as Array<Record<string, unknown>>;
            const latestFy = statements.length > 0 ? statements[statements.length - 1] : null;
            const revenueDisplay = latestFy?.total_revenue_inr
              ? `₹${Number(latestFy.total_revenue_inr).toLocaleString("en-IN", { maximumFractionDigits: 1 })} Cr`
              : latestFy?.revenue
              ? `₹${Number(latestFy.revenue).toLocaleString("en-IN", { maximumFractionDigits: 1 })} Cr`
              : "Not available";

            const peDisplay = val.pe_ratio_diluted?.value
              ? `${val.pe_ratio_diluted.value}x`
              : report.document_type === "DRHP"
              ? "DRHP (Unstated)"
              : "Not available";

            const debtEquity = hlth.debt_to_equity?.value
              ? String(hlth.debt_to_equity.value)
              : "Not available";

            return (
              <Link
                key={report.id}
                href={`/reports/${report.id}`}
                className="group flex flex-col justify-between rounded-xl border border-border bg-surface p-5 shadow-subtle hover:border-primary/60 hover:shadow-card transition-all"
              >
                <div>
                  {/* Top Bar: Doc Type & Filing Date */}
                  <div className="flex items-center justify-between text-xs">
                    <Badge
                      variant={report.document_type === "RHP" ? "subtle" : "outline"}
                      size="sm"
                    >
                      {report.document_type}
                    </Badge>
                    <span className="flex items-center gap-1 text-[11px] text-text-subtle font-mono">
                      <Calendar className="h-3 w-3" />
                      <span>{new Date(report.created_at).toLocaleDateString()}</span>
                    </span>
                  </div>

                  {/* Company Name */}
                  <h3 className="text-base font-bold text-text group-hover:text-primary transition-colors mt-2.5 line-clamp-1">
                    {report.company_name}
                  </h3>
                  <p className="text-xs text-text-muted mt-0.5 line-clamp-1">
                    {report.document_type === "RHP"
                      ? "Red Herring Prospectus (Final Price Band)"
                      : "Draft Prospectus for Public Review"}
                  </p>

                  {/* Quick Metric Pills */}
                  <div className="grid grid-cols-3 gap-2 mt-4 pt-3 border-t border-border/60 text-xs">
                    <div className="rounded-md bg-surface-subtle p-2">
                      <span className="text-[10px] text-text-subtle block uppercase font-mono tracking-tight">
                        Revenue
                      </span>
                      <span className="text-xs font-bold text-text tabular-nums truncate block mt-0.5">
                        {revenueDisplay}
                      </span>
                    </div>

                    <div className="rounded-md bg-surface-subtle p-2">
                      <span className="text-[10px] text-text-subtle block uppercase font-mono tracking-tight">
                        P/E
                      </span>
                      <span className="text-xs font-bold text-text tabular-nums truncate block mt-0.5">
                        {peDisplay}
                      </span>
                    </div>

                    <div className="rounded-md bg-surface-subtle p-2">
                      <span className="text-[10px] text-text-subtle block uppercase font-mono tracking-tight">
                        D/E
                      </span>
                      <span className="text-xs font-bold text-text tabular-nums truncate block mt-0.5">
                        {debtEquity}
                      </span>
                    </div>
                  </div>
                </div>

                {/* Footer Bar */}
                <div className="flex items-center justify-between text-xs pt-3 mt-4 border-t border-border/60 text-text-muted">
                  <span className="flex items-center gap-1 text-[11px] text-concern-low font-medium">
                    <ShieldAlert className="h-3.5 w-3.5" />
                    <span>{redFlags.length} Risk Flag{redFlags.length === 1 ? "" : "s"}</span>
                  </span>

                  <span className="inline-flex items-center gap-1 font-semibold text-primary group-hover:translate-x-0.5 transition-transform">
                    <span>Inspect IPO</span>
                    <ArrowRight className="h-3.5 w-3.5" />
                  </span>
                </div>
              </Link>
            );
          })}
        </div>
      )}

      {initialLimit && filteredReports.length > initialLimit && (
        <div className="text-center pt-2">
          <Link
            href="/reports"
            className="inline-flex h-9 items-center justify-center rounded-md border border-border bg-surface px-5 text-xs font-semibold text-text hover:bg-surface-subtle transition-colors gap-1.5"
          >
            <span>View All {filteredReports.length} Analyzed IPOs</span>
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
      )}
    </div>
  );
};
