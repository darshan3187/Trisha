import * as React from "react";
import type { Metadata } from "next";
import Link from "next/link";
import { IpoListings } from "@/components/ipo/IpoListings";
import { siteConfig } from "@/lib/config";
import { Button } from "@/components/ui/Button";
import { UploadCloud, BarChart3 } from "lucide-react";

export const metadata: Metadata = {
  title: `IPO Listings & Directory — ${siteConfig.name}`,
  description:
    "Explore analyzed Indian IPO offer documents with verified balance sheets, P/E valuations, peer comparisons, and verifiable citations.",
};

export default function ReportsListPage() {
  return (
    <div className="max-w-7xl mx-auto space-y-8">
      {/* Directory Page Hero Header */}
      <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-4 pb-2 border-b border-border/60">
        <div>
          <h1 className="text-3xl font-extrabold tracking-tight text-text">
            IPO Listings & Prospectus Directory
          </h1>
          <p className="text-sm text-text-muted mt-1 leading-relaxed max-w-2xl">
            Browse and filter through analyzed Indian public offerings. Every number, margin, multiple, and risk flag is grounded deterministically in official DRHP and RHP documents.
          </p>
        </div>

        <div className="flex items-center gap-2.5 shrink-0">
          <Link href="/compare">
            <Button variant="outline" size="sm" className="gap-1.5">
              <BarChart3 className="h-4 w-4" />
              <span>Compare Filings</span>
            </Button>
          </Link>
          <Link href="/upload">
            <Button size="sm" className="gap-1.5 shadow-subtle">
              <UploadCloud className="h-4 w-4" />
              <span>Analyze New Filing</span>
            </Button>
          </Link>
        </div>
      </div>

      {/* Main Screener & Listings Component */}
      <IpoListings showTitle={false} />
    </div>
  );
}
