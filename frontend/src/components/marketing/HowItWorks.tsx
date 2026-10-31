import * as React from "react";
import { UploadCloud, FileSpreadsheet, ShieldAlert, FileText } from "lucide-react";

export const HowItWorks: React.FC = () => {
  const steps = [
    {
      stepNumber: "01",
      icon: UploadCloud,
      title: "Upload Offer Document",
      description:
        "Provide an official DRHP or RHP PDF (up to 600 pages). A SHA-256 hash verifies integrity and prevents duplicate processing.",
    },
    {
      stepNumber: "02",
      icon: FileSpreadsheet,
      title: "Deterministic Extraction",
      description:
        "Tables, restated balance sheets, profit statements, and risk disclosures are indexed with verifiable page boundaries.",
    },
    {
      stepNumber: "03",
      icon: ShieldAlert,
      title: "Rule-Based Evaluation",
      description:
        "Financial ratios are computed strictly via python code formulas. Risk criteria flag material debt, litigation, or concentration.",
    },
    {
      stepNumber: "04",
      icon: FileText,
      title: "Interactive Review",
      description:
        "Inspect the structured report. Every figure includes a direct citation back to the exact page and table in the filed prospectus.",
    },
  ];

  return (
    <section id="how-it-works" className="py-16 sm:py-24 bg-surface">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="mx-auto max-w-3xl text-center">
          <h2 className="text-xs font-bold uppercase tracking-wider text-primary">
            Pipeline Transparency
          </h2>
          <p className="mt-2 text-3xl font-bold tracking-tight text-text sm:text-4xl">
            Four disciplined steps from filing to clarity
          </p>
          <p className="mt-4 text-base text-text-muted">
            Our pipeline is auditable, repeatable, and deterministic. No black-box guesses or opaque scores.
          </p>
        </div>

        <div className="mt-16 grid grid-cols-1 gap-8 md:grid-cols-2 lg:grid-cols-4 relative">
          {steps.map((item, idx) => {
            const Icon = item.icon;
            return (
              <div
                key={idx}
                className="relative rounded-2xl border border-border bg-surface-subtle p-6 transition-all hover:bg-surface hover:shadow-card flex flex-col justify-between"
              >
                <div>
                  <div className="flex items-center justify-between">
                    <span className="font-mono text-2xl font-bold text-text-subtle/50">
                      {item.stepNumber}
                    </span>
                    <div className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-surface border border-border text-primary shadow-sm">
                      <Icon className="h-5 w-5" />
                    </div>
                  </div>
                  <h3 className="mt-5 text-base font-semibold text-text">
                    {item.title}
                  </h3>
                  <p className="mt-2 text-sm text-text-muted leading-relaxed">
                    {item.description}
                  </p>
                </div>

                <div className="mt-6 pt-4 border-t border-border/60 flex items-center gap-1.5 text-xs text-primary font-medium">
                  <span>Audited pipeline stage</span>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
};
