"use client";

import * as React from "react";
import { Accordion, AccordionItem } from "@/components/ui/Accordion";
import { siteConfig } from "@/lib/config";

export const FaqAccordion: React.FC = () => {
  return (
    <section id="faq" className="py-16 sm:py-24 bg-surface">
      <div className="mx-auto max-w-4xl px-4 sm:px-6 lg:px-8">
        <div className="text-center mb-12">
          <h2 className="text-xs font-bold uppercase tracking-wider text-primary">
            Frequently Asked Questions
          </h2>
          <p className="mt-2 text-3xl font-bold tracking-tight text-text sm:text-4xl">
            Clear answers to common questions
          </p>
          <p className="mt-4 text-base text-text-muted">
            Everything you need to know about our analysis methodology, data handling, and regulatory boundaries.
          </p>
        </div>

        <div className="rounded-2xl border border-border bg-surface-subtle p-6 sm:p-8">
          <Accordion>
            <AccordionItem
              title="Does this platform provide investment advice or recommendations?"
              defaultOpen={true}
            >
              <p>
                No. {siteConfig.name} is strictly an analytical and educational research software utility. It does not provide investment advice, trading calls, price targets, or portfolio guidance.
              </p>
              <p className="mt-2">
                We are not a SEBI-registered Investment Adviser (RIA) or Research Analyst (RA). All calculations and flags are derived directly from the issuer&apos;s filed disclosures to assist your independent evaluation.
              </p>
            </AccordionItem>

            <AccordionItem title="How accurate is the financial data extraction?">
              <p>
                Financial figures, balance sheet items, and risk factors are extracted using deterministic table parsing algorithms and linked directly to their page coordinates in the source PDF.
              </p>
              <p className="mt-2">
                While our extraction routines maintain strict verification standards, investors must always verify critical figures against the official prospectus by clicking the embedded page citations.
              </p>
            </AccordionItem>

            <AccordionItem title="Which document types are supported?">
              <p>
                The platform currently supports official Draft Red Herring Prospectus (DRHP) and Red Herring Prospectus (RHP) PDF documents filed in India for equity public offerings.
              </p>
              <p className="mt-2">
                Uploaded files must be valid PDF documents up to 600 pages and under 50 MB in size.
              </p>
            </AccordionItem>

            <AccordionItem title="How is my personal data and document privacy handled?">
              <p>
                In alignment with India&apos;s Digital Personal Data Protection (DPDP) Act, documents and analysis jobs remain strictly isolated to your user account. We never share your session data with unauthorized third parties.
              </p>
              <p className="mt-2">
                Network connections are encrypted via TLS, and user IP addresses are transformed using salted SHA-256 cryptographic hashes for security logging without storing raw addresses.
              </p>
            </AccordionItem>

            <AccordionItem title="Can I permanently delete my account and uploaded files?">
              <p>
                Yes. Under our data minimization policies, you have complete control over your data. You can delete your account at any time from your account settings.
              </p>
              <p className="mt-2">
                Account deletion permanently removes your profile, uploaded PDF documents, extracted data tables, and user-configured exit rules from our storage.
              </p>
            </AccordionItem>
          </Accordion>
        </div>
      </div>
    </section>
  );
};
