import * as React from "react";
import Link from "next/link";
import { siteConfig } from "@/lib/config";
import { DisclaimerBanner } from "@/components/layout/DisclaimerBanner";
import { FileText, Layers, Sliders, User } from "lucide-react";

export default function AppLayoutShell({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <div className="flex min-h-screen flex-col bg-background">
      <DisclaimerBanner variant="statutory" />
      {/* App Shell Navigation Bar */}
      <header className="sticky top-0 z-40 border-b border-border bg-surface">
        <div className="mx-auto flex h-14 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
          <div className="flex items-center gap-6">
            <Link href="/" className="flex items-center gap-2 font-bold text-sm text-text">
              <span className="flex h-6 w-6 items-center justify-center rounded bg-primary text-primary-foreground font-mono text-xs">
                IP
              </span>
              <span>{siteConfig.name}</span>
            </Link>

            <nav className="hidden sm:flex items-center gap-1 text-xs font-medium text-text-muted">
              <Link
                href="/upload"
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md hover:bg-surface-subtle hover:text-text transition-colors"
              >
                <FileText className="h-3.5 w-3.5" />
                Upload Document
              </Link>
              <Link
                href="/compare"
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md hover:bg-surface-subtle hover:text-text transition-colors"
              >
                <Layers className="h-3.5 w-3.5" />
                Compare Filings
              </Link>
              <Link
                href="/planner"
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md hover:bg-surface-subtle hover:text-text transition-colors"
              >
                <Sliders className="h-3.5 w-3.5" />
                Exit Rules
              </Link>
            </nav>
          </div>

          <div className="flex items-center gap-3">
            <Link
              href="/account"
              className="inline-flex items-center gap-1 text-xs text-text-muted hover:text-text"
            >
              <User className="h-4 w-4" />
              <span className="hidden sm:inline">Account</span>
            </Link>
            <Link
              href="/disclaimer"
              className="text-xs text-text-subtle hover:underline"
            >
              Disclaimer
            </Link>
          </div>
        </div>
      </header>

      {/* Main Content Area */}
      <main id="main-content" className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl mx-auto w-full">
        {children}
      </main>

      <footer className="border-t border-border py-4 text-center text-xs text-text-subtle">
        Educational IPO Analysis Workspace • Data grounded in official filings.
      </footer>
    </div>
  );
}
