import * as React from "react";
import Link from "next/link";
import { siteConfig } from "@/lib/config";
import { DisclaimerBanner } from "@/components/layout/DisclaimerBanner";
import { ArrowLeft } from "lucide-react";

export default function AuthLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <div className="flex min-h-screen flex-col bg-surface-subtle">
      <DisclaimerBanner variant="statutory" />
      <div className="flex items-center justify-between p-4 sm:p-6 max-w-7xl mx-auto w-full">
        <Link
          href="/"
          className="inline-flex items-center gap-1.5 text-xs font-medium text-text-muted hover:text-text transition-colors"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to overview
        </Link>
        <span className="font-mono text-xs text-text-subtle font-semibold">
          {siteConfig.name}
        </span>
      </div>

      <main id="main-content" className="flex flex-1 items-center justify-center p-4 sm:p-8">
        <div className="w-full max-w-md">{children}</div>
      </main>

      <footer className="py-6 text-center text-xs text-text-subtle">
        Educational IPO Analysis • 18+ Verified Access Only
      </footer>
    </div>
  );
}
