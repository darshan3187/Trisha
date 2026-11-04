import * as React from "react";
import Link from "next/link";
import { Badge } from "@/components/ui/Badge";
import { Footnote } from "@/components/ui/Footnote";
import { ArrowRight, CheckCircle2, ShieldAlert } from "lucide-react";

export const Hero: React.FC = () => {
  return (
    <section className="relative overflow-hidden pt-12 pb-20 sm:pt-20 sm:pb-28">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-12 lg:gap-8 items-center">
          {/* Headline & Value Proposition */}
          <div className="lg:col-span-7 space-y-6 text-center lg:text-left">
            <div className="inline-flex items-center gap-2 rounded-full bg-surface-subtle border border-border px-3 py-1 text-xs font-medium text-text-muted">
              <span className="flex h-2 w-2 rounded-full bg-concern-low" />
              <span>SEBI-Compliant Deterministic Prospectus Analysis</span>
            </div>

            <h1 className="text-4xl sm:text-5xl lg:text-6xl font-extrabold tracking-tight text-text leading-[1.15]">
              Understand IPO filings in plain English.
            </h1>

            <p className="text-base sm:text-lg text-text-muted max-w-2xl mx-auto lg:mx-0 leading-relaxed">
              Cut through 500-page DRHP and RHP documents. Extract verified financial ratios, review rule-based risk flags, and trace every claim back to its exact source page.
            </p>

            <div className="flex flex-col sm:flex-row items-center justify-center lg:justify-start gap-3 pt-2">
              <Link
                href="/upload"
                className="w-full sm:w-auto inline-flex h-11 items-center justify-center rounded-md bg-primary px-6 text-sm font-semibold text-primary-foreground shadow-card hover:bg-primary-hover transition-colors gap-2"
              >
                <span>Upload a Prospectus</span>
                <ArrowRight className="h-4 w-4" />
              </Link>

              <Link
                href="/reports"
                className="w-full sm:w-auto inline-flex h-11 items-center justify-center rounded-md border border-border bg-surface px-6 text-sm font-medium text-text hover:bg-surface-subtle transition-colors"
              >
                Explore Sample Analysis
              </Link>
            </div>

            <p className="text-xs text-text-subtle pt-1">
              Grounded strictly in regulatory disclosures • Zero recommendations or return promises
            </p>
          </div>

          {/* Interactive Real Component Preview (Sample Data) */}
          <div className="lg:col-span-5" id="sample-preview">
            <div className="relative mx-auto max-w-md rounded-2xl border border-border bg-surface p-2 shadow-elevated">
              <div className="flex items-center justify-between px-3 py-2 border-b border-border/60 text-xs">
                <div className="flex items-center gap-2">
                  <span className="h-2 w-2 rounded-full bg-red-400" />
                  <span className="h-2 w-2 rounded-full bg-amber-400" />
                  <span className="h-2 w-2 rounded-full bg-green-400" />
                  <span className="font-mono font-medium text-text-muted ml-1">
                    REPORT PREVIEW
                  </span>
                </div>
                <span className="rounded bg-amber-100 text-amber-900 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider">
                  SAMPLE DATA
                </span>
              </div>

              <div className="p-4 space-y-4">
                <div>
                  <div className="flex items-center justify-between">
                    <h3 className="font-bold text-text text-base">
                      Alpha Tech Ltd (Sample DRHP)
                    </h3>
                    <Badge variant="outline">DRHP</Badge>
                  </div>
                  <p className="text-xs text-text-muted mt-0.5">
                    Filed for initial public issue • 482 Pages analyzed
                  </p>
                </div>

                {/* Key Ratio Cards */}
                <div className="grid grid-cols-2 gap-2 text-xs">
                  <div className="rounded-lg border border-border bg-surface-subtle p-3">
                    <span className="text-text-subtle block">P/E Ratio (Diluted)</span>
                    <span className="text-base font-bold text-text tabular-nums">
                      24.8x
                    </span>
                    <span className="text-[10px] text-text-muted block mt-0.5">
                      Peer Median: 28.1x <Footnote id={112} />
                    </span>
                  </div>

                  <div className="rounded-lg border border-border bg-surface-subtle p-3">
                    <span className="text-text-subtle block">Debt to Equity</span>
                    <span className="text-base font-bold text-text tabular-nums">
                      0.32
                    </span>
                    <span className="text-[10px] text-text-muted block mt-0.5">
                      Restated FY24 <Footnote id={145} />
                    </span>
                  </div>
                </div>

                {/* Red Flag Evidence Snippet */}
                <div className="rounded-lg border border-concern-high-border bg-concern-high-surface p-3 text-xs">
                  <div className="flex items-center gap-1.5 font-semibold text-concern-high-text mb-1">
                    <ShieldAlert className="h-3.5 w-3.5 shrink-0" />
                    <span>Flag R-03: Promoter Pledge Detected</span>
                  </div>
                  <p className="text-text-muted leading-relaxed">
                    Promoters have pledged 78.4% of outstanding equity shares as collateral for working capital loans.
                  </p>
                  <div className="mt-2 text-[10px] font-mono text-concern-high-text font-medium">
                    Verified on Source Page 68, Para 3
                  </div>
                </div>

                <div className="pt-1 flex items-center justify-between text-[11px] text-text-subtle border-t border-border/70">
                  <span className="flex items-center gap-1">
                    <CheckCircle2 className="h-3 w-3 text-concern-low" />
                    Deterministic Math (Python Decimal)
                  </span>
                  <span>100% Citation Grounded</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
};
