import * as React from "react";
import type { Metadata } from "next";
import { siteConfig } from "@/lib/config";
import { Hero } from "@/components/marketing/Hero";
import { SourceStrip } from "@/components/marketing/SourceStrip";
import { IpoListings } from "@/components/ipo/IpoListings";
import { ProblemSection } from "@/components/marketing/ProblemSection";
import { FeaturesSection } from "@/components/marketing/FeatureBlock";
import { HowItWorks } from "@/components/marketing/HowItWorks";
import { TrustSecurity } from "@/components/marketing/TrustSecurity";
import { FaqAccordion } from "@/components/marketing/FaqAccordion";
import { FinalCta } from "@/components/marketing/FinalCta";

export const metadata: Metadata = {
  title: `${siteConfig.name} - Plain-Language Indian IPO Prospectus Research`,
  description:
    "Evaluate Indian DRHP and RHP filings with deterministic ratio extraction, verifiable page citations, rule-based risk flags, and custom exit planning.",
  openGraph: {
    title: `${siteConfig.name} - Plain-Language Indian IPO Prospectus Research`,
    description:
      "Deterministic prospectus analysis grounded in official DRHP and RHP filings with page-level citations.",
    type: "website",
  },
};

export default function MarketingPage() {
  return (
    <div className="flex flex-col">
      {/* 1. Hero */}
      <Hero />

      {/* 2. Source strip */}
      <SourceStrip />

      {/* 3. Live Directory & Screener Section */}
      <section id="directory" className="py-14 bg-surface border-y border-border/80">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <IpoListings initialLimit={6} showTitle={true} />
        </div>
      </section>

      {/* 4. Problem & Solution Section */}
      <ProblemSection />

      {/* 5. Features section (alternating blocks) */}
      <FeaturesSection />

      {/* 6. How it works (4 deterministic pipeline stages) */}
      <HowItWorks />

      {/* 7. Trust, security & AI disclosure */}
      <TrustSecurity />

      {/* 8. FAQ accordion */}
      <FaqAccordion />

      {/* 9. Final Call to Action */}
      <FinalCta />
    </div>
  );
}
