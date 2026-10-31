import * as React from "react";
import { FileCheck2, Database, ShieldCheck } from "lucide-react";

export const SourceStrip: React.FC = () => {
  return (
    <section className="border-y border-border bg-surface-subtle py-6">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="flex flex-col md:flex-row items-center justify-between gap-4 text-center md:text-left">
          <div className="flex items-center gap-2">
            <ShieldCheck className="h-5 w-5 text-concern-low shrink-0" />
            <p className="text-xs sm:text-sm font-semibold text-text">
              Directly grounded in official regulatory filings
            </p>
          </div>

          <div className="flex flex-wrap items-center justify-center gap-2 sm:gap-4 text-xs font-medium text-text-muted">
            <span className="inline-flex items-center gap-1.5 rounded-full border border-border bg-surface px-3 py-1">
              <FileCheck2 className="h-3.5 w-3.5 text-text-subtle" />
              Draft Red Herring Prospectus (DRHP)
            </span>
            <span className="inline-flex items-center gap-1.5 rounded-full border border-border bg-surface px-3 py-1">
              <FileCheck2 className="h-3.5 w-3.5 text-text-subtle" />
              Red Herring Prospectus (RHP)
            </span>
            <span className="inline-flex items-center gap-1.5 rounded-full border border-border bg-surface px-3 py-1">
              <Database className="h-3.5 w-3.5 text-text-subtle" />
              Final Offer Documents
            </span>
          </div>
        </div>
      </div>
    </section>
  );
};
