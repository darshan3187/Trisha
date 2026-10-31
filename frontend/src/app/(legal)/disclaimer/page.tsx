import type { Metadata } from "next";
import { siteConfig } from "@/lib/config";
import { ShieldAlert, Cpu } from "lucide-react";

export const metadata: Metadata = {
  title: "Statutory Investment Disclaimer & AI Disclosure (Draft)",
  description:
    "Statutory investment disclaimer, non-advisory notice, and AI transparency disclosure.",
};

export default function DisclaimerPage() {
  return (
    <article className="prose prose-slate max-w-none text-text">
      <header className="border-b border-border pb-6 mb-8">
        <span className="inline-block rounded bg-amber-100 text-amber-900 px-2.5 py-0.5 text-xs font-semibold mb-2">
          DRAFT — PENDING LEGAL COUNSEL REVIEW
        </span>
        <h1 className="text-3xl font-bold tracking-tight text-text">
          Statutory Investment Disclaimer & AI Disclosure
        </h1>
        <p className="text-sm text-text-muted mt-2">
          Last Updated: October 31, 2026 • Document Reference: {siteConfig.legal.disclaimerVersion}
        </p>
      </header>

      <section className="space-y-8 text-sm leading-relaxed text-text">
        {/* Primary Investment Disclaimer Block */}
        <div className="rounded-lg bg-surface-subtle p-5 border border-border space-y-3">
          <div className="flex items-center gap-2 text-text font-semibold text-sm">
            <ShieldAlert className="h-5 w-5 text-concern-mod shrink-0" />
            <span>Primary Statutory Investment Notice</span>
          </div>
          <blockquote className="border-l-4 border-concern-mod pl-4 italic text-text-muted text-xs leading-relaxed my-2">
            This platform generates quantitative metrics, financial ratios, and qualitative summaries from publicly available draft red herring prospectuses (DRHP) and red herring prospectuses (RHP) using automated and AI-assisted software. All outputs are provided for educational and informational analysis only. It is not investment advice, a research recommendation, or an offer or solicitation to buy or sell any security. We do not advise on whether to participate in, subscribe to, or sell any initial public offering. Information extracted may contain errors or be modified by subsequent regulatory addenda. Users must independently verify all figures against official filings on SEBI, BSE, and NSE websites and consult a SEBI-registered financial adviser before taking investment decisions. Equity securities carry high capital risk. Past financial performance does not guarantee future results.
          </blockquote>
        </div>

        {/* AI Transparency & Architecture Disclosure */}
        <div id="ai-disclosure" className="space-y-4">
          <h2 className="text-xl font-semibold text-text flex items-center gap-2">
            <Cpu className="h-5 w-5 text-accent" />
            <span>AI Use Disclosure & Transparency</span>
          </h2>
          <p className="text-text-muted">
            To ensure complete auditability, {siteConfig.name} maintains a strict division between artificial intelligence processing and deterministic mathematical computation:
          </p>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 my-4">
            <div className="rounded-lg border border-border p-4 bg-surface shadow-subtle">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-accent mb-2">
                What Uses AI (LLM)
              </h3>
              <ul className="text-xs text-text-muted space-y-2">
                <li>• Parsing and extracting structured JSON entities from dense prospectus tables and sections.</li>
                <li>• Summarizing qualitative management risk factors into concise, thematic bullet points.</li>
                <li>• <em>Constraint:</em> Every LLM output is grounded by page references and checked for hallucinated numbers.</li>
              </ul>
            </div>

            <div className="rounded-lg border border-border p-4 bg-surface shadow-subtle">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-concern-low-text mb-2">
                What NEVER Uses AI (Pure Code)
              </h3>
              <ul className="text-xs text-text-muted space-y-2">
                <li>• All valuation ratios (P/E, P/B, Market Cap) are computed using exact Python <code>Decimal</code> arithmetic.</li>
                <li>• Balance sheet consistency reconciliations (Checks V-01..V-10).</li>
                <li>• Red flag rule triggers (R-01..R-12) based on fixed numerical thresholds.</li>
                <li>• The AI never assigns ratings, grades, or severity decisions.</li>
              </ul>
            </div>
          </div>
        </div>

        {/* Regulatory Boundaries */}
        <div>
          <h2 className="text-lg font-semibold text-text mb-2">Regulatory Classification</h2>
          <p className="text-text-muted">
            The platform is structured in accordance with the SEBI (Research Analysts) Regulations, 2014 and SEBI (Investment Advisers) Regulations, 2013 as a technological self-directed research tool. The platform operates on a default &ldquo;facts only&rdquo; mode, providing factual data extracted from official filings without providing price predictions, return forecasts, or trading recommendations.
          </p>
        </div>
      </section>
    </article>
  );
}
