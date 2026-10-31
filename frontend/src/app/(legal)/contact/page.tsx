import type { Metadata } from "next";
import { siteConfig } from "@/lib/config";
import { Mail, MapPin, Clock, ShieldCheck } from "lucide-react";

export const metadata: Metadata = {
  title: "Grievance Redressal & Contact (Draft)",
  description:
    "Designated Grievance Officer and contact details under the DPDP Act, 2023.",
};

export default function ContactPage() {
  return (
    <article className="prose prose-slate max-w-none text-text">
      <header className="border-b border-border pb-6 mb-8">
        <span className="inline-block rounded bg-amber-100 text-amber-900 px-2.5 py-0.5 text-xs font-semibold mb-2">
          DRAFT — PENDING LEGAL COUNSEL REVIEW
        </span>
        <h1 className="text-3xl font-bold tracking-tight text-text">
          Grievance Redressal & Contact
        </h1>
        <p className="text-sm text-text-muted mt-2">
          Published under the Digital Personal Data Protection Act, 2023 and the Consumer Protection (E-Commerce) Rules, 2020.
        </p>
      </header>

      <section className="space-y-6 text-sm leading-relaxed text-text">
        <p className="text-text-muted">
          If you have questions, inquiries, concerns regarding your personal data, or wish to exercise your rights under the DPDP Act, please reach out to our designated Grievance Officer:
        </p>

        <div className="rounded-xl border border-border bg-surface-subtle p-6 space-y-4">
          <div className="flex items-start gap-3">
            <ShieldCheck className="h-5 w-5 text-concern-low shrink-0 mt-0.5" />
            <div>
              <h3 className="font-semibold text-text text-base">
                {siteConfig.legal.grievanceOfficerName}
              </h3>
              <p className="text-xs text-text-muted">Designated Grievance & Data Protection Officer</p>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-2 border-t border-border/80 text-xs">
            <div className="flex items-center gap-2 text-text-muted">
              <Mail className="h-4 w-4 text-text-subtle shrink-0" />
              <span>Email: <a href={`mailto:${siteConfig.legal.grievanceEmail}`} className="text-accent underline">{siteConfig.legal.grievanceEmail}</a></span>
            </div>

            <div className="flex items-center gap-2 text-text-muted">
              <Clock className="h-4 w-4 text-text-subtle shrink-0" />
              <span>Response Timeline: Within 30 days of receipt</span>
            </div>
          </div>

          <div className="flex items-start gap-2 pt-2 border-t border-border/80 text-xs text-text-muted">
            <MapPin className="h-4 w-4 text-text-subtle shrink-0 mt-0.5" />
            <span>
              <strong>Registered Office:</strong> {siteConfig.legal.registeredOfficeAddress}
            </span>
          </div>
        </div>

        <div>
          <h2 className="text-lg font-semibold text-text mb-2">Escalation to Data Protection Board</h2>
          <p className="text-text-muted text-xs">
            If your grievance is not resolved within thirty (30) days or if you are dissatisfied with the response provided by the Grievance Officer, you hold the statutory right to escalate your complaint to the Data Protection Board of India in accordance with the DPDP Rules.
          </p>
        </div>
      </section>
    </article>
  );
}
