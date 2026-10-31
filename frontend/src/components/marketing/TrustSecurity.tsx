import * as React from "react";
import { ShieldCheck, Cpu, Code2, Lock, Trash2, HelpCircle } from "lucide-react";
import { Link } from "@/components/ui/Link";

export const TrustSecurity: React.FC = () => {
  const trustPoints = [
    {
      icon: Code2,
      title: "Deterministic Code Calculations",
      description:
        "Financial ratios and growth rates are calculated purely using Python code formulas—never by probabilistic generative language models.",
    },
    {
      icon: ShieldCheck,
      title: "Verifiable Page-Level Citations",
      description:
        "Every data point connects to its specific page number and table in the source DRHP or RHP, enabling immediate manual verification.",
    },
    {
      icon: Cpu,
      title: "Clear AI Boundary & Transparency",
      description:
        "AI is used strictly for parsing prose summaries and categorizing qualitative text. AI never produces investment recommendations or return forecasts.",
    },
    {
      icon: Lock,
      title: "Zero Cross-User Data Exposure",
      description:
        "Multi-tenant isolation ensures your uploaded documents, notes, and custom exit rules are accessible only within your authenticated session.",
    },
    {
      icon: Trash2,
      title: "Complete Account & Data Deletion",
      description:
        "In alignment with India's DPDP Act, deleting your account instantly and permanently deletes your uploaded files, jobs, and personal records from our storage.",
    },
    {
      icon: HelpCircle,
      title: "Pure Research & Education Tool",
      description:
        "We are an analytical software utility, not a SEBI-registered Investment Adviser or Research Analyst. You make 100% of your own investment decisions.",
    },
  ];

  return (
    <section id="trust" className="py-16 sm:py-24 bg-surface-subtle border-t border-border">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="mx-auto max-w-3xl text-center">
          <h2 className="text-xs font-bold uppercase tracking-wider text-primary">
            Trust & Transparency
          </h2>
          <p className="mt-2 text-3xl font-bold tracking-tight text-text sm:text-4xl">
            Built for rigor, privacy, and accountability
          </p>
          <p className="mt-4 text-base text-text-muted">
            We hold ourselves to strict standards of transparency. We state only what our system actually does.
          </p>
        </div>

        <div className="mt-12 grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {trustPoints.map((item, index) => {
            const Icon = item.icon;
            return (
              <div
                key={index}
                className="rounded-xl border border-border bg-surface p-6 shadow-sm flex flex-col justify-between"
              >
                <div>
                  <div className="inline-flex h-9 w-9 items-center justify-center rounded-lg bg-surface-subtle text-primary border border-border">
                    <Icon className="h-5 w-5" />
                  </div>
                  <h3 className="mt-4 text-base font-semibold text-text">
                    {item.title}
                  </h3>
                  <p className="mt-2 text-xs text-text-muted leading-relaxed">
                    {item.description}
                  </p>
                </div>
              </div>
            );
          })}
        </div>

        <div className="mt-12 rounded-2xl border border-border bg-surface p-6 sm:p-8 flex flex-col md:flex-row items-center justify-between gap-6">
          <div className="space-y-1 text-center md:text-left">
            <h3 className="text-base font-bold text-text">
              Want to inspect our compliance and security protocols?
            </h3>
            <p className="text-xs text-text-muted">
              Read our full statutory disclosures, AI methodology statement, and DPDP privacy policy.
            </p>
          </div>
          <div className="flex flex-wrap items-center justify-center gap-3">
            <Link
              href="/disclaimer"
              variant="button"
              buttonVariant="outline"
            >
              Read Full Disclaimer
            </Link>
            <Link
              href="/privacy"
              variant="button"
              buttonVariant="outline"
            >
              Privacy Policy (DPDP)
            </Link>
          </div>
        </div>
      </div>
    </section>
  );
};
