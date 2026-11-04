import * as React from "react";
import Link from "next/link";
import { ArrowRight, ShieldCheck } from "lucide-react";

export const FinalCta: React.FC = () => {
  return (
    <section className="py-16 sm:py-24 bg-surface-subtle border-t border-border">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="rounded-3xl border border-border bg-surface p-8 sm:p-12 lg:p-16 text-center shadow-card relative overflow-hidden">
          <div className="mx-auto max-w-2xl space-y-6">
            <div className="inline-flex items-center gap-2 rounded-full bg-surface-subtle border border-border px-3.5 py-1 text-xs font-medium text-text-muted">
              <ShieldCheck className="h-4 w-4 text-concern-low" />
              <span>Independent & Deterministic</span>
            </div>

            <h2 className="text-3xl sm:text-4xl lg:text-5xl font-extrabold tracking-tight text-text">
              Evaluate IPO filings with confidence and clarity.
            </h2>

            <p className="text-base sm:text-lg text-text-muted leading-relaxed">
              Upload a DRHP or RHP filing to inspect verified ratios, review objective risk flags, and trace every finding back to its source page.
            </p>

            <div className="flex flex-col sm:flex-row items-center justify-center gap-3 pt-2">
              <Link
                href="/upload"
                className="w-full sm:w-auto inline-flex h-12 items-center justify-center rounded-md bg-primary px-8 text-base font-semibold text-primary-foreground shadow-card hover:bg-primary-hover transition-colors gap-2"
              >
                <span>Upload a Prospectus</span>
                <ArrowRight className="h-4 w-4" />
              </Link>

              <Link
                href="/reports"
                className="w-full sm:w-auto inline-flex h-12 items-center justify-center rounded-md border border-border bg-surface px-8 text-base font-medium text-text hover:bg-surface-subtle transition-colors"
              >
                Explore Sample Analysis
              </Link>
            </div>

            <p className="text-xs text-text-subtle pt-2">
              Strictly educational software. Not a SEBI-registered advisory service.
            </p>
          </div>
        </div>
      </div>
    </section>
  );
};
