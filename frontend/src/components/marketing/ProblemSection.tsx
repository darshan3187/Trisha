import * as React from "react";
import { BookOpen, Layers, Search, EyeOff } from "lucide-react";

export const ProblemSection: React.FC = () => {
  const problems = [
    {
      icon: BookOpen,
      title: "500+ Page Offer Documents",
      description:
        "Draft Red Herring Prospectuses contain vital information, but navigating hundreds of pages of legal prose and restated statements is daunting for individual investors.",
    },
    {
      icon: Layers,
      title: "Scattered Financial Disclosures",
      description:
        "Key data points—such as promoter transactions, debt schedules, and proceeds utilization—are dispersed across disparate annexures and footnotes.",
    },
    {
      icon: Search,
      title: "Dense Risk Factor Sections",
      description:
        "Over seventy pages of standard boilerplate risks can obscure company-specific concerns, outstanding litigation, or high customer concentration.",
    },
    {
      icon: EyeOff,
      title: "Social Media Noise",
      description:
        "Unverified online commentary and unofficial claims often drown out the audited, regulatory disclosures that matter most when evaluating an issue.",
    },
  ];

  return (
    <section className="py-16 sm:py-24 bg-surface">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="mx-auto max-w-3xl text-center">
          <h2 className="text-xs font-bold uppercase tracking-wider text-primary">
            The Analysis Challenge
          </h2>
          <p className="mt-2 text-3xl font-bold tracking-tight text-text sm:text-4xl">
            Offer documents are thorough. Finding key facts shouldn&apos;t be exhausting.
          </p>
          <p className="mt-4 text-base text-text-muted">
            Regulators require issuers to disclose everything. We help you read, structure, and verify those disclosures with clarity and precision.
          </p>
        </div>

        <div className="mt-12 grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {problems.map((item, index) => {
            const Icon = item.icon;
            return (
              <div
                key={index}
                className="relative rounded-xl border border-border bg-surface-subtle p-6 transition-shadow hover:shadow-card"
              >
                <div className="inline-flex h-10 w-10 items-center justify-center rounded-lg bg-surface border border-border text-primary shadow-sm">
                  <Icon className="h-5 w-5" />
                </div>
                <h3 className="mt-4 text-base font-semibold text-text">
                  {item.title}
                </h3>
                <p className="mt-2 text-sm text-text-muted leading-relaxed">
                  {item.description}
                </p>
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
};
