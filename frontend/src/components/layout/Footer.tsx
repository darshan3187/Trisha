import * as React from "react";
import Link from "next/link";
import { siteConfig } from "@/lib/config";
import { ShieldCheck, FileSearch } from "lucide-react";

export const Footer: React.FC = () => {
  return (
    <footer className="border-t border-border bg-surface text-text-muted">
      <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8 lg:py-16">
        <div className="grid grid-cols-1 gap-8 md:grid-cols-4 lg:grid-cols-5">
          {/* Brand Info */}
          <div className="md:col-span-2 space-y-4">
            <div className="flex items-center gap-2">
              <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-primary text-primary-foreground text-xs font-bold shadow-subtle">
                <FileSearch className="h-3.5 w-3.5" />
              </span>
              <div className="flex items-baseline gap-1">
                <span className="text-base font-extrabold tracking-tight text-text">IPO</span>
                <span className="text-base font-bold text-primary">Lens</span>
              </div>
            </div>
            <p className="text-sm text-text-muted max-w-sm leading-relaxed">
              Automated financial metrics extraction, validation, and deterministic risk flag identification directly from official Indian IPO offer documents (DRHP & RHP).
            </p>
            <div className="inline-flex items-center gap-2 rounded-md bg-surface-subtle px-3 py-1.5 text-xs text-text-muted border border-border">
              <ShieldCheck className="h-4 w-4 text-concern-low shrink-0" />
              <span>Grounded in official SEBI regulatory filings with page citations.</span>
            </div>
          </div>

          {/* Links Column 1: Product */}
          <div>
            <h4 className="text-xs font-semibold text-text uppercase tracking-wider mb-4">
              Product & Tools
            </h4>
            <ul className="space-y-2.5 text-sm">
              {siteConfig.footerLinks.product.map((link) => (
                <li key={link.label}>
                  <Link
                    href={link.href}
                    className="hover:text-text transition-colors"
                  >
                    {link.label}
                  </Link>
                </li>
              ))}
            </ul>
          </div>

          {/* Links Column 2: Legal & Compliance */}
          <div>
            <h4 className="text-xs font-semibold text-text uppercase tracking-wider mb-4">
              Legal & Compliance
            </h4>
            <ul className="space-y-2.5 text-sm">
              {siteConfig.footerLinks.legal.map((link) => (
                <li key={link.label}>
                  <Link
                    href={link.href}
                    className="hover:text-text transition-colors"
                  >
                    {link.label}
                  </Link>
                </li>
              ))}
            </ul>
          </div>

          {/* Links Column 3: Trust & Safety */}
          <div>
            <h4 className="text-xs font-semibold text-text uppercase tracking-wider mb-4">
              Transparency
            </h4>
            <ul className="space-y-2.5 text-sm">
              {siteConfig.footerLinks.trust.map((link) => (
                <li key={link.label}>
                  <Link
                    href={link.href}
                    className="hover:text-text transition-colors"
                  >
                    {link.label}
                  </Link>
                </li>
              ))}
            </ul>
          </div>
        </div>

        {/* Full Mandatory Statutory Disclaimer */}
        <div className="mt-12 pt-8 border-t border-border/80">
          <div className="rounded-lg bg-surface-subtle/80 p-4 border border-border/70 text-xs text-text-muted leading-relaxed space-y-2">
            <p className="font-semibold text-text uppercase tracking-wider">
              Statutory Investment & Educational Disclaimer (DRAFT - Pending Legal Review):
            </p>
            <p>
              This software platform provides automated quantitative metrics extraction and rule-based risk flag identification for educational and informational purposes only. It is NOT investment advice, a research recommendation, or an offer or solicitation to participate in any security. We do not provide recommendations or verdicts on any IPO. Information is extracted from publicly available draft prospectuses (DRHP) and red herring prospectuses (RHP) and may contain errors or be subject to subsequent regulatory revisions. Users must verify all claims against official filings published on SEBI, BSE, and NSE websites and consult a SEBI-registered financial professional before taking financial decisions. Investments in equity securities carry capital risk. Past financial performance does not indicate future outcomes.
            </p>
          </div>

          <div className="mt-6 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-text-subtle">
            <p>
              © {new Date().getFullYear()} {siteConfig.legal.entityName}. All rights reserved.
            </p>
            <p className="text-center sm:text-right">
              DPDP Act, 2023 Compliant Notice v{siteConfig.legal.dpdpNoticeVersion} • Educational Information Tool
            </p>
          </div>
        </div>
      </div>
    </footer>
  );
};
