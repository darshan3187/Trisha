import * as React from "react";
import { Badge } from "@/components/ui/Badge";
import { Footnote } from "@/components/ui/Footnote";
import { ArrowRight, CheckCircle2, FileText, Scale, Clock } from "lucide-react";
import { siteConfig } from "@/lib/config";

interface FeatureBlockProps {
  eyebrow: string;
  title: string;
  description: string;
  reversed?: boolean;
  linkHref?: string;
  linkLabel?: string;
  children: React.ReactNode;
}

export const FeatureBlock: React.FC<FeatureBlockProps> = ({
  eyebrow,
  title,
  description,
  reversed = false,
  linkHref,
  linkLabel,
  children,
}) => {
  return (
    <div
      className={`grid grid-cols-1 lg:grid-cols-12 gap-8 lg:gap-12 items-center py-12 sm:py-16 ${
        reversed ? "lg:grid-flow-dense" : ""
      }`}
    >
      <div
        className={`lg:col-span-6 space-y-4 ${
          reversed ? "lg:col-start-7 text-left" : "text-left"
        }`}
      >
        <span className="text-xs font-bold uppercase tracking-wider text-primary">
          {eyebrow}
        </span>
        <h3 className="text-2xl sm:text-3xl font-bold tracking-tight text-text">
          {title}
        </h3>
        <p className="text-base text-text-muted leading-relaxed">
          {description}
        </p>
        {linkHref && linkLabel && (
          <div className="pt-2">
            <a
              href={linkHref}
              className="inline-flex items-center gap-1.5 text-sm font-semibold text-primary hover:text-primary-hover transition-colors"
            >
              <span>{linkLabel}</span>
              <ArrowRight className="h-4 w-4" />
            </a>
          </div>
        )}
      </div>

      <div
        className={`lg:col-span-6 ${
          reversed ? "lg:col-start-1" : ""
        }`}
      >
        <div className="rounded-2xl border border-border bg-surface p-4 sm:p-6 shadow-card">
          {children}
        </div>
      </div>
    </div>
  );
};

export const FeaturesSection: React.FC = () => {
  const isFactsOnly = siteConfig.scoringMode === "facts_only";

  return (
    <section id="features" className="py-16 sm:py-24 bg-surface-subtle border-t border-border">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="mx-auto max-w-3xl text-center mb-12">
          <h2 className="text-xs font-bold uppercase tracking-wider text-primary">
            Key Capabilities
          </h2>
          <p className="mt-2 text-3xl font-bold tracking-tight text-text sm:text-4xl">
            Clarity on every page. Grounded in arithmetic.
          </p>
          <p className="mt-4 text-base text-text-muted">
            {isFactsOnly
              ? "Verified facts, objective ratios, and transparent risk flags directly from the offer document."
              : "Comprehensive valuation metrics, governance flags, and verifiable risk assessments."}
          </p>
        </div>

        {/* Feature 1: Facts & Ratios */}
        <FeatureBlock
          eyebrow="Objective Data"
          title="Extracted Financial Ratios"
          description="Key metrics like P/E, Debt-to-Equity, ROCE, and Operating Margins are parsed from restated financial statements and computed with transparent, auditable formulas."
          linkHref="#how-it-works"
          linkLabel="See how numbers are extracted"
        >
          <div className="space-y-3">
            <div className="flex items-center justify-between border-b border-border pb-2">
              <span className="text-xs font-semibold text-text">Key Financial Metrics (Sample)</span>
              <Badge variant="outline">Verified Formula</Badge>
            </div>
            <div className="grid grid-cols-2 gap-3 text-xs">
              <div className="rounded-lg bg-surface-subtle p-3 border border-border">
                <span className="text-text-subtle block">Restated PAT Margin</span>
                <span className="text-lg font-bold text-text tabular-nums">14.2%</span>
                <span className="text-[10px] text-text-muted block mt-0.5">FY24 Annualized <Footnote id={101} /></span>
              </div>
              <div className="rounded-lg bg-surface-subtle p-3 border border-border">
                <span className="text-text-subtle block">Debt / Equity Ratio</span>
                <span className="text-lg font-bold text-text tabular-nums">0.38</span>
                <span className="text-[10px] text-text-muted block mt-0.5">Post-Issue Projected <Footnote id={102} /></span>
              </div>
              <div className="rounded-lg bg-surface-subtle p-3 border border-border">
                <span className="text-text-subtle block">Operating Cash Flow</span>
                <span className="text-lg font-bold text-text tabular-nums">₹128.4 Cr</span>
                <span className="text-[10px] text-text-muted block mt-0.5">Cash Flow Statement <Footnote id={103} /></span>
              </div>
              <div className="rounded-lg bg-surface-subtle p-3 border border-border">
                <span className="text-text-subtle block">Fresh Issue Portion</span>
                <span className="text-lg font-bold text-text tabular-nums">65.0%</span>
                <span className="text-[10px] text-text-muted block mt-0.5">₹650 Cr of ₹1,000 Cr <Footnote id={104} /></span>
              </div>
            </div>
          </div>
        </FeatureBlock>

        {/* Feature 2: Page Citations */}
        <FeatureBlock
          reversed
          eyebrow="Auditability"
          title="Verifiable Page Citations"
          description="No unsupported claims. Every single metric and statement is tethered to its original page number and table heading in the filed PDF."
          linkHref="#trust"
          linkLabel="Explore our verification standard"
        >
          <div className="rounded-xl border border-border bg-surface p-4 space-y-3">
            <div className="flex items-center gap-2 text-xs font-semibold text-text">
              <FileText className="h-4 w-4 text-primary" />
              <span>Source Citation Inspector</span>
            </div>
            <div className="rounded-lg bg-surface-subtle p-3 border border-border text-xs space-y-2">
              <div className="flex items-center justify-between text-text-subtle">
                <span>DRHP Document Reference</span>
                <span className="font-mono text-[11px] font-bold text-primary">Page 184, Table 12.3</span>
              </div>
              <blockquote className="border-l-2 border-primary/50 pl-2 italic text-text text-[11px] leading-relaxed">
                &ldquo;Outstanding borrowings as on December 31, 2023 aggregated to INR 2,450.80 million comprising secured term loans and working capital facilities.&rdquo;
              </blockquote>
              <div className="flex items-center gap-1.5 text-[10px] text-concern-low font-medium pt-1">
                <CheckCircle2 className="h-3 w-3" />
                <span>Text matched against source document</span>
              </div>
            </div>
          </div>
        </FeatureBlock>

        {/* Feature 3: Risk Flags */}
        <FeatureBlock
          eyebrow="Objective Scrutiny"
          title="Rule-Based Risk Flags"
          description="Clear criteria highlight material factors: heavy dependence on top 5 customers, negative operating cash flows, pending promoter litigation, or sudden spikes in pre-IPO valuation."
          linkHref="#how-it-works"
          linkLabel="Review risk detection criteria"
        >
          <div className="space-y-2.5">
            <div className="flex items-center justify-between border-b border-border pb-2 text-xs">
              <span className="font-semibold text-text">Detected Material Risk Indicators</span>
              <span className="text-[10px] text-text-muted">3 items flagged</span>
            </div>
            <div className="rounded-lg border border-border bg-surface p-3 flex items-start gap-3">
              <Badge variant="concern-mod" size="sm" className="mt-0.5">MODERATE</Badge>
              <div className="text-xs">
                <p className="font-semibold text-text">Customer Concentration</p>
                <p className="text-text-muted mt-0.5">Top 3 clients account for 68.4% of consolidated revenue in FY24.</p>
                <span className="text-[10px] text-text-subtle mt-1 block">Source: DRHP Page 218</span>
              </div>
            </div>
            <div className="rounded-lg border border-border bg-surface p-3 flex items-start gap-3">
              <Badge variant="concern-mod" size="sm" className="mt-0.5">MODERATE</Badge>
              <div className="text-xs">
                <p className="font-semibold text-text">Promoter Litigation</p>
                <p className="text-text-muted mt-0.5">Ongoing direct tax demand dispute aggregating to ₹14.2 Crore.</p>
                <span className="text-[10px] text-text-subtle mt-1 block">Source: DRHP Page 312</span>
              </div>
            </div>
          </div>
        </FeatureBlock>

        {/* Feature 4: User-Defined Exit Rules */}
        <FeatureBlock
          reversed
          eyebrow="Disciplined Planning"
          title="Your Own Pre-Listing Exit Rules"
          description="Define personal listing criteria and target boundaries in advance. Formulating rules before listing day helps maintain disciplined objectivity without emotional volatility."
          linkHref="#trust"
          linkLabel="Understand user-defined rules"
        >
          <div className="space-y-3">
            <div className="flex items-center justify-between border-b border-border pb-2">
              <div className="flex items-center gap-1.5 text-xs font-semibold text-text">
                <Clock className="h-4 w-4 text-primary" />
                <span>Pre-Listing Rule Template</span>
              </div>
              <Badge variant="subtle">User-Configured</Badge>
            </div>
            <div className="rounded-lg bg-surface-subtle p-3 border border-border text-xs space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-text-subtle">Target Listing Gain Scenario</span>
                <span className="font-semibold text-text tabular-nums">+15% to +20%</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-text-subtle">Action on Opening Below Issue Price</span>
                <span className="font-semibold text-text">Re-evaluate fundamentals</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-text-subtle">Long-term Review Horizon</span>
                <span className="font-semibold text-text">Post Q2 quarterly results</span>
              </div>
            </div>
            <p className="text-[11px] text-text-subtle italic">
              *Rules are strictly user-authored; the platform never creates, recommends, or automates trading decisions.
            </p>
          </div>
        </FeatureBlock>

        {/* Feature 5: Compare View */}
        <FeatureBlock
          eyebrow="Benchmarking"
          title="Side-by-Side Comparison"
          description="Compare metrics across issuers within the same sector. Contrast revenue growth, margin trajectory, working capital cycles, and valuation multiples without biased rankings."
          linkHref="#how-it-works"
          linkLabel="Explore comparison structure"
        >
          <div className="space-y-2">
            <div className="flex items-center justify-between border-b border-border pb-2 text-xs">
              <div className="flex items-center gap-1.5 font-semibold text-text">
                <Scale className="h-4 w-4 text-primary" />
                <span>Peer Financial Comparison</span>
              </div>
              <span className="text-[10px] text-text-muted">Standardized Metrics</span>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-border text-text-subtle">
                    <th className="py-2 font-medium">Metric</th>
                    <th className="py-2 font-medium">Alpha Tech (Issuer)</th>
                    <th className="py-2 font-medium">Peer Median</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border/60 tabular-nums">
                  <tr>
                    <td className="py-2 text-text font-medium">P/E (Diluted)</td>
                    <td className="py-2 text-text font-semibold">24.8x</td>
                    <td className="py-2 text-text-muted">28.1x</td>
                  </tr>
                  <tr>
                    <td className="py-2 text-text font-medium">EBITDA Margin</td>
                    <td className="py-2 text-text font-semibold">18.4%</td>
                    <td className="py-2 text-text-muted">15.9%</td>
                  </tr>
                  <tr>
                    <td className="py-2 text-text font-medium">Debt / Equity</td>
                    <td className="py-2 text-text font-semibold">0.32</td>
                    <td className="py-2 text-text-muted">0.45</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </FeatureBlock>
      </div>
    </section>
  );
};
