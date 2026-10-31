import * as React from "react";
import { Navbar } from "@/components/layout/Navbar";
import { Footer } from "@/components/layout/Footer";
import { DisclaimerBanner } from "@/components/layout/DisclaimerBanner";

export default function LegalLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <div className="flex min-h-screen flex-col bg-background">
      <DisclaimerBanner variant="draft" />
      <Navbar />
      <main id="main-content" className="flex-1 py-12 px-4 sm:px-6 lg:px-8">
        <div className="mx-auto max-w-3xl rounded-xl border border-border bg-surface p-6 sm:p-10 shadow-subtle">
          {children}
        </div>
      </main>
      <Footer />
    </div>
  );
}
