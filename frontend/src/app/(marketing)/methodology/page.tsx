import * as React from "react";
import type { Metadata } from "next";
import Link from "next/link";
import { siteConfig } from "@/lib/config";
import { Card, CardHeader, CardTitle, CardDescription } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import {
  ShieldCheck,
  Cpu,
  FileCheck2,
  Calculator,
  AlertTriangle,
  ArrowRight,
  BookOpen,
} from "lucide-react";

export const metadata: Metadata = {
  title: `Research Methodology & Compliance — ${siteConfig.name}`,
  description:
    "Learn how IPO Lens deterministically extracts, validates, and analyzes Indian IPO prospectuses (DRHP and RHP) using exact Python Decimal math and page-level citations.",
};

export default function MethodologyPage() {
  const formulas = [
    {
      metric: "Diluted Price-to-Earnings (P/E)",
      formula: "Offer Price (Cap) ÷ Restated Diluted EPS (Latest FY)",
      purpose: "Evaluates how much investors pay per rupee of latest reported net earnings. For DRHPs where price is unstated, marked as unstated.",
    },
    {
      metric: "Debt-to-Equity Ratio",
      formula: "Total Debt (Long-Term + Short-Term Borrowings) ÷ Total Net Worth",
      purpose: "Assesses company leverage and capital stability prior to issue proceeds.",
    },
    {
      metric: "Return on Net Worth (RoNW)",
      formula: "(Restated Profit After Tax ÷ Closing Net Worth) × 100",
      purpose: "Measures capital efficiency and rate of return on shareholders' equity.",
    },
    {
      metric: "Fresh Issue vs. OFS Split",
      formula: "Fresh Proceeds ÷ Total Issue Size (and OFS Proceeds ÷ Total Issue Size)",
      purpose: "Distinguishes capital flowing directly into company balance sheet for growth vs. secondary proceeds flowing to selling shareholders.",
    },
    {
      metric: "General Corporate Purposes (GCP) Share",
      formula: "(GCP Allocation ÷ Total Fresh Issue Size) × 100",
      purpose: "Monitors allocation to unearmarked corporate expenditures (SEBI statutory ceiling is 25% of fresh issue).",
    },
  ];

  return (
    <div className="mx-auto max-w-5xl px-4 py-12 sm:px-6 lg:px-8 space-y-12">
      {/* Title Header */}
      <div className="space-y-3">
        <div className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-primary/10 text-primary text-xs font-semibold">
          <BookOpen className="h-3.5 w-3.5" />
          <span>Research Standards</span>
        </div>
        <h1 className="text-3xl sm:text-4xl font-extrabold tracking-tight text-text">
          IPO Lens Methodology & Extraction Architecture
        </h1>
        <p className="text-sm sm:text-base text-text-muted leading-relaxed">
          How IPO Lens extracts, verifies, calculates, and audits data from 500-page Indian IPO Draft Red Herring Prospectuses (DRHP) and Red Herring Prospectuses (RHP).
        </p>
      </div>

      {/* Core Principles Grid */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <Card className="shadow-subtle">
          <CardHeader>
            <Cpu className="h-6 w-6 text-primary mb-1" />
            <CardTitle className="text-base font-bold text-text">Deterministic Math</CardTitle>
            <CardDescription className="text-xs">
              All financial arithmetic is executed using Python Decimal math. No LLM ever calculates financial ratios or totals.
            </CardDescription>
          </CardHeader>
        </Card>

        <Card className="shadow-subtle">
          <CardHeader>
            <FileCheck2 className="h-6 w-6 text-concern-low mb-1" />
            <CardTitle className="text-base font-bold text-text">100% Citation Grounded</CardTitle>
            <CardDescription className="text-xs">
              Every single financial input, restated balance, and risk flag is anchored directly to its exact physical PDF source page.
            </CardDescription>
          </CardHeader>
        </Card>

        <Card className="shadow-subtle">
          <CardHeader>
            <ShieldCheck className="h-6 w-6 text-primary mb-1" />
            <CardTitle className="text-base font-bold text-text">SEBI Regulatory Neutrality</CardTitle>
            <CardDescription className="text-xs">
              Strictly non-advisory. Zero &ldquo;buy/sell&rdquo; verdicts, zero speculative target prices, and zero return promises.
            </CardDescription>
          </CardHeader>
        </Card>
      </div>

      {/* Pipeline Architecture Walkthrough */}
      <div className="space-y-6">
        <h2 className="text-2xl font-bold tracking-tight text-text">
          4-Stage Extraction Pipeline
        </h2>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
          <div className="rounded-xl border border-border bg-surface p-5 space-y-2">
            <div className="flex items-center justify-between">
              <span className="font-mono text-primary font-bold">STAGE 01</span>
              <Badge variant="subtle">Vector Text & OCR</Badge>
            </div>
            <h3 className="font-bold text-sm text-text">Vector PDF Ingestion & OCR Fallback</h3>
            <p className="text-text-muted leading-relaxed">
              Native text elements and financial tables are ingested directly from PDF vector streams via PyMuPDF. If a document page contains scanned imagery, local Tesseract OCR processes the page.
            </p>
          </div>

          <div className="rounded-xl border border-border bg-surface p-5 space-y-2">
            <div className="flex items-center justify-between">
              <span className="font-mono text-primary font-bold">STAGE 02</span>
              <Badge variant="subtle">Reconciliation</Badge>
            </div>
            <h3 className="font-bold text-sm text-text">Entity & Unit Normalization</h3>
            <p className="text-text-muted leading-relaxed">
              Financial statement rows are normalized into standard restated balance sheet and profit & loss structures. Currency scales (INR Crores, Lakhs, Millions) are standardized with verifiable conversion logs.
            </p>
          </div>

          <div className="rounded-xl border border-border bg-surface p-5 space-y-2">
            <div className="flex items-center justify-between">
              <span className="font-mono text-primary font-bold">STAGE 03</span>
              <Badge variant="subtle">Python Decimal</Badge>
            </div>
            <h3 className="font-bold text-sm text-text">Metric & Valuation Calculations</h3>
            <p className="text-text-muted leading-relaxed">
              Standardized ratios are computed deterministically. If an input is absent from a DRHP (such as the unannounced price band), the output explicitly displays &ldquo;Not available&rdquo; rather than an invented estimate.
            </p>
          </div>

          <div className="rounded-xl border border-border bg-surface p-5 space-y-2">
            <div className="flex items-center justify-between">
              <span className="font-mono text-primary font-bold">STAGE 04</span>
              <Badge variant="subtle">Auditable Rules</Badge>
            </div>
            <h3 className="font-bold text-sm text-text">Rule-Based Red Flag Identification</h3>
            <p className="text-text-muted leading-relaxed">
              A library of 13 objective rules evaluates statutory risk disclosures: high promoter share pledging, negative operating cash flows, high OFS concentration, and excessive general corporate allocations.
            </p>
          </div>
        </div>
      </div>

      {/* Financial Formulas Table */}
      <div className="space-y-4">
        <div className="flex items-center gap-2">
          <Calculator className="h-5 w-5 text-primary" />
          <h2 className="text-2xl font-bold tracking-tight text-text">
            Standard Financial Metric Formulas
          </h2>
        </div>
        <p className="text-xs sm:text-sm text-text-muted">
          All formulas strictly mirror standard SEBI ICDR regulations and Indian Accounting Standards (Ind AS).
        </p>

        <div className="overflow-x-auto rounded-xl border border-border bg-surface shadow-subtle">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="border-b border-border bg-surface-subtle">
                <th className="p-3.5 font-bold text-text">Metric Name</th>
                <th className="p-3.5 font-bold text-text">Deterministic Formula</th>
                <th className="p-3.5 font-bold text-text">Analytical Purpose</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {formulas.map((item) => (
                <tr key={item.metric} className="hover:bg-surface-subtle/40 transition-colors">
                  <td className="p-3.5 font-semibold text-text whitespace-nowrap">
                    {item.metric}
                  </td>
                  <td className="p-3.5 font-mono text-[11px] text-primary whitespace-nowrap">
                    {item.formula}
                  </td>
                  <td className="p-3.5 text-text-muted leading-relaxed">
                    {item.purpose}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Missing Data Policy */}
      <div className="rounded-2xl border border-border bg-surface p-6 sm:p-8 space-y-4 shadow-subtle">
        <div className="flex items-center gap-2 text-concern-low">
          <AlertTriangle className="h-5 w-5" />
          <h3 className="text-base font-bold text-text">Explicit Missing-Data Policy</h3>
        </div>
        <p className="text-xs sm:text-sm text-text-muted leading-relaxed">
          In financial prospectus research, missing data carries significant legal meaning. When a company files a <strong>Draft Red Herring Prospectus (DRHP)</strong>, the offer price, issue dates, and exact valuation multiples are intentionally unstated pending SEBI approval. IPO Lens <strong>never replaces missing data with fabricated or zero values</strong>. If a metric cannot be determined from the filing, it is explicitly flagged as <code className="font-mono text-primary font-semibold">&ldquo;Not available in this document&rdquo;</code> or <code className="font-mono text-primary font-semibold">&ldquo;DRHP (Unstated)&rdquo;</code>.
        </p>
        <div className="pt-2">
          <Link href="/reports">
            <Button size="sm" className="gap-2">
              <span>Explore Real IPO Filings</span>
              <ArrowRight className="h-4 w-4" />
            </Button>
          </Link>
        </div>
      </div>
    </div>
  );
}
