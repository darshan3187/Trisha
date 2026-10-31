import * as React from "react";
import type { Metadata } from "next";
import { siteConfig } from "@/lib/config";
import { Hero } from "@/components/marketing/Hero";
import { SourceStrip } from "@/components/marketing/SourceStrip";
import { ProblemSection } from "@/components/marketing/ProblemSection";
import { FeaturesSection } from "@/components/marketing/FeatureBlock";
import { HowItWorks } from "@/components/marketing/HowItWorks";
import { TrustSecurity } from "@/components/marketing/TrustSecurity";
import { FaqAccordion } from "@/components/marketing/FaqAccordion";
import { FinalCta } from "@/components/marketing/FinalCta";

export const metadata: Metadata = {
  title: `${siteConfig.name} - Plain-Language IPO Prospectus Analysis`,
  description:
    "Evaluate DRHP and RHP filings with deterministic ratio extraction, verifiable page citations, rule-based risk flags, and custom exit planning.",
  openGraph: {
    title: `${siteConfig.name} - Plain-Language IPO Prospectus Analysis`,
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

      {/* 3. Problem section */}
      <ProblemSection />

      {/* 4. Features section (5 alternating blocks) */}
      <FeaturesSection />

      {/* 5. How it works (4 pipeline stages) */}
      <HowItWorks />

      {/* 6. Trust, security & AI disclosure */}
      <TrustSecurity />

      {/* 7. FAQ accordion */}
      <FaqAccordion />

      {/* 8. Final Call to Action */}
      <FinalCta />
    </div>
  );
}
