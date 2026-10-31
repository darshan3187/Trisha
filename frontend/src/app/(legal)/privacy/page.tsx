import type { Metadata } from "next";
import { siteConfig } from "@/lib/config";

export const metadata: Metadata = {
  title: "Privacy Policy & Notice (Draft)",
  description:
    "DPDP Act, 2023 compliant privacy policy and data subject rights disclosure.",
};

export default function PrivacyPolicyPage() {
  return (
    <article className="prose prose-slate max-w-none text-text">
      <header className="border-b border-border pb-6 mb-8">
        <span className="inline-block rounded bg-amber-100 text-amber-900 px-2.5 py-0.5 text-xs font-semibold mb-2">
          DRAFT — PENDING LEGAL COUNSEL REVIEW
        </span>
        <h1 className="text-3xl font-bold tracking-tight text-text">
          Privacy Policy & DPDP Notice
        </h1>
        <p className="text-sm text-text-muted mt-2">
          Last Updated: October 31, 2026 • Version {siteConfig.legal.dpdpNoticeVersion}
        </p>
      </header>

      <section className="space-y-6 text-sm leading-relaxed text-text">
        <div>
          <h2 className="text-lg font-semibold text-text mb-2">1. Data Fiduciary Overview</h2>
          <p className="text-text-muted">
            <strong>{siteConfig.legal.entityName}</strong> acts as the Data Fiduciary under the Digital Personal Data Protection Act, 2023 (&ldquo;DPDP Act&rdquo;) in respect of the personal data collected through {siteConfig.name}.
          </p>
        </div>

        <div>
          <h2 className="text-lg font-semibold text-text mb-2">2. What Data We Collect & Why</h2>
          <div className="overflow-x-auto my-4 rounded-md border border-border">
            <table className="w-full text-xs text-left">
              <thead className="bg-surface-subtle border-b border-border text-text font-semibold">
                <tr>
                  <th className="p-3">Category</th>
                  <th className="p-3">Data Points</th>
                  <th className="p-3">Purpose & Lawful Basis</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border/60 text-text-muted">
                <tr>
                  <td className="p-3 font-medium text-text">Account Data</td>
                  <td className="p-3">Email address, password hash, age confirmation</td>
                  <td className="p-3">Account creation, authentication, age 18+ compliance verification.</td>
                </tr>
                <tr>
                  <td className="p-3 font-medium text-text">Consent Logs</td>
                  <td className="p-3">Document type, version accepted, timestamp, salted IP hash</td>
                  <td className="p-3">Audit evidence of statutory acceptance under DPDP requirements.</td>
                </tr>
                <tr>
                  <td className="p-3 font-medium text-text">Workspace Content</td>
                  <td className="p-3">Uploaded DRHP/RHP PDFs, exit rule plans</td>
                  <td className="p-3">Generating user-requested quantitative analyses and scenario tables.</td>
                </tr>
              </tbody>
            </table>
          </div>
          <p className="text-xs text-text-subtle">
            <strong>Data Minimisation Commitment:</strong> We do NOT collect PAN, Aadhaar, bank account numbers, demat IDs, or broker trading passwords.
          </p>
        </div>

        <div>
          <h2 className="text-lg font-semibold text-text mb-2">3. IP Address Minimisation (Salted Hashing)</h2>
          <p className="text-text-muted">
            In compliance with DPDP data minimisation principles, your client IP address is never stored in plain text when recording consent. The server applies a cryptographic salt and hashes the address using SHA-256 before recording the audit entry, preventing reverse identification.
          </p>
        </div>

        <div>
          <h2 className="text-lg font-semibold text-text mb-2" id="rights">4. Your Data Subject Rights (DPDP Act)</h2>
          <p className="text-text-muted mb-3">
            Under the DPDP Act, 2023, you hold the following statutory rights regarding your personal data:
          </p>
          <ul className="list-disc pl-5 text-text-muted space-y-1.5 text-xs">
            <li>
              <strong>Right to Access & Portability:</strong> You may export a complete, portable JSON file containing your account profile, consent records, uploaded document metadata, and exit plans via the data rights endpoint.
            </li>
            <li>
              <strong>Right to Correction & Updating:</strong> You may update your profile details and exit rules at any time.
            </li>
            <li>
              <strong>Right to Erasure:</strong> You may permanently delete all your uploaded documents, generated reports, and exit plans through self-service account deletion.
            </li>
            <li>
              <strong>Right of Grievance Redressal:</strong> You may submit complaints to our Grievance Officer, who will respond within statutory timelines (typically within 30 days).
            </li>
          </ul>
        </div>

        <div>
          <h2 className="text-lg font-semibold text-text mb-2">5. Third-Party Service Processors</h2>
          <p className="text-text-muted">
            We partner with trusted infrastructure and model providers (&ldquo;Data Processors&rdquo;) under strict confidentiality terms:
          </p>
          <ul className="list-disc pl-5 text-text-muted space-y-1 text-xs mt-2">
            <li><strong>Cloud Hosting & Database:</strong> ISO 27001 / SOC 2 certified cloud infrastructure.</li>
            <li><strong>LLM Inference:</strong> Google Gemini API (used solely for processing public prospectus text; no personal account data or email addresses are sent to the LLM).</li>
          </ul>
        </div>

        <div>
          <h2 className="text-lg font-semibold text-text mb-2">6. Grievance Officer & Contact</h2>
          <p className="text-text-muted text-xs">
            To exercise your DPDP rights or file an inquiry, contact our designated Grievance Officer at{" "}
            <a href={`mailto:${siteConfig.legal.grievanceEmail}`} className="text-accent underline">
              {siteConfig.legal.grievanceEmail}
            </a>.
          </p>
        </div>
      </section>
    </article>
  );
}
