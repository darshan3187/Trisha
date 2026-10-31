import type { Metadata } from "next";
import { siteConfig } from "@/lib/config";

export const metadata: Metadata = {
  title: "Terms of Service (Draft)",
  description:
    "Standard terms of service and acceptable use agreement for the educational IPO Prospectus Analyzer.",
};

export default function TermsOfServicePage() {
  return (
    <article className="prose prose-slate max-w-none text-text">
      <header className="border-b border-border pb-6 mb-8">
        <span className="inline-block rounded bg-amber-100 text-amber-900 px-2.5 py-0.5 text-xs font-semibold mb-2">
          DRAFT — PENDING LEGAL COUNSEL REVIEW
        </span>
        <h1 className="text-3xl font-bold tracking-tight text-text">
          Terms of Service
        </h1>
        <p className="text-sm text-text-muted mt-2">
          Last Updated: October 31, 2026 • Version {siteConfig.legal.termsVersion}
        </p>
      </header>

      <section className="space-y-6 text-sm leading-relaxed text-text">
        <div>
          <h2 className="text-lg font-semibold text-text mb-2">1. Who We Are</h2>
          <p className="text-text-muted">
            These Terms of Service govern your access to and use of {siteConfig.name} (&ldquo;Platform&rdquo;, &ldquo;Service&rdquo;), operated by{" "}
            <strong>{siteConfig.legal.entityName}</strong>, having its registered office at{" "}
            <em>{siteConfig.legal.registeredOfficeAddress}</em>.
          </p>
        </div>

        <div>
          <h2 className="text-lg font-semibold text-text mb-2">2. Eligibility (18+ Only)</h2>
          <p className="text-text-muted">
            The Service is strictly restricted to individuals who are at least 18 years of age and competent to enter into a legally binding contract under the Indian Contract Act, 1872. By creating an account or accessing the Platform, you affirm and warrant that you are at least 18 years old.
          </p>
        </div>

        <div>
          <h2 className="text-lg font-semibold text-text mb-2">3. Not Investment Advice (SEBI Notice)</h2>
          <div className="rounded-md bg-surface-subtle p-4 border border-border">
            <p className="font-medium text-text text-xs uppercase tracking-wide mb-1">
              Statutory Educational Notice:
            </p>
            <p className="text-text-muted text-xs">
              {siteConfig.name} provides automated technological data extraction, consistency validation, and rule-based metric analysis. <strong>The Platform is not a SEBI-registered Research Analyst or Investment Adviser.</strong> The Platform does not provide investment recommendations, price targets, buy/sell ratings, or guidance on whether to participate in any initial public offering. All financial figures are derived from official regulatory filings, and users are solely responsible for conducting independent due diligence.
            </p>
          </div>
        </div>

        <div>
          <h2 className="text-lg font-semibold text-text mb-2">4. AI-Assisted Processing & Verification</h2>
          <p className="text-text-muted">
            Certain qualitative sections of company prospectuses are extracted and summarized using artificial intelligence models. While we implement strict schema constraints and citation validation, automated extraction may contain errors, omissions, or ambiguities. You agree that you will verify all figures and claims against the official Draft Red Herring Prospectus (DRHP) or Red Herring Prospectus (RHP) filed with SEBI and stock exchanges.
          </p>
        </div>

        <div>
          <h2 className="text-lg font-semibold text-text mb-2">5. User Accounts & Security</h2>
          <p className="text-text-muted">
            You agree to provide true, accurate, and complete registration information. You are solely responsible for maintaining the confidentiality of your authentication credentials. You must immediately notify our support team of any unauthorized use or security breach of your account.
          </p>
        </div>

        <div>
          <h2 className="text-lg font-semibold text-text mb-2">6. Acceptable Use Policy</h2>
          <p className="text-text-muted">
            You agree not to: (a) attempt to reverse-engineer, decompile, or extract the source code of the pipeline; (b) upload corrupted, malicious, or non-PDF files; (c) scrape or harvest data systematically using automated bots; or (d) redistribute or resell generated reports without explicit written consent.
          </p>
        </div>

        <div>
          <h2 className="text-lg font-semibold text-text mb-2">7. Governing Law & Jurisdiction</h2>
          <p className="text-text-muted">
            These Terms shall be governed by and construed in accordance with the laws of India. Any disputes arising out of or in connection with these Terms shall be subject to the exclusive jurisdiction of the competent courts in{" "}
            <strong>{siteConfig.legal.jurisdictionCity}</strong>.
          </p>
        </div>

        <div>
          <h2 className="text-lg font-semibold text-text mb-2">8. Grievance Officer</h2>
          <p className="text-text-muted">
            In accordance with the Information Technology Act, 2000 and the Digital Personal Data Protection Act, 2023, the contact details of the Grievance Officer are:
          </p>
          <ul className="list-disc pl-5 text-xs text-text-muted space-y-1 mt-2">
            <li><strong>Officer:</strong> {siteConfig.legal.grievanceOfficerName}</li>
            <li><strong>Email:</strong> {siteConfig.legal.grievanceEmail}</li>
            <li><strong>Address:</strong> {siteConfig.legal.registeredOfficeAddress}</li>
          </ul>
        </div>
      </section>
    </article>
  );
}
