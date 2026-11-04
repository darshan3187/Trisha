"use client";

import * as React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Menu, X, FileSearch, Sparkles } from "lucide-react";


export const Navbar: React.FC = () => {
  const [mobileMenuOpen, setMobileMenuOpen] = React.useState(false);
  const pathname = usePathname();

  const navItems = [
    { label: "IPO Listings", href: "/reports" },
    { label: "IPO Analysis", href: "/upload" },
    { label: "Compare IPOs", href: "/compare" },
    { label: "About / Methodology", href: "/methodology" },
  ];

  return (
    <header className="sticky top-0 z-40 w-full border-b border-border/80 bg-surface/95 backdrop-blur-md transition-colors">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
        {/* Brand Logo & Wordmark */}
        <div className="flex items-center gap-8">
          <Link
            href="/"
            className="flex items-center gap-2.5 text-base font-bold tracking-tight text-text hover:text-primary transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary rounded"
          >
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary text-primary-foreground shadow-subtle">
              <FileSearch className="h-4 w-4" />
            </span>
            <div className="flex items-baseline gap-1">
              <span className="text-base font-extrabold tracking-tight text-text">IPO</span>
              <span className="text-base font-bold text-primary">Lens</span>
            </div>
          </Link>

          {/* Desktop Navigation Links */}
          <nav className="hidden md:flex items-center gap-1 text-sm font-medium">
            {navItems.map((item) => {
              const isActive =
                item.href === "/"
                  ? pathname === "/"
                  : pathname?.startsWith(item.href);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`px-3 py-1.5 rounded-md transition-colors ${
                    isActive
                      ? "text-primary font-semibold bg-surface-subtle"
                      : "text-text-muted hover:text-text hover:bg-surface-subtle/50"
                  }`}
                >
                  {item.label}
                </Link>
              );
            })}
          </nav>
        </div>

        {/* Desktop Quick CTA */}
        <div className="hidden sm:flex items-center gap-3">
          <Link
            href="/upload"
            className="inline-flex h-9 items-center justify-center gap-1.5 rounded-md bg-primary px-4 text-xs font-semibold text-primary-foreground shadow-subtle hover:bg-primary-hover transition-colors"
          >
            <Sparkles className="h-3.5 w-3.5" />
            <span>Analyze New IPO</span>
          </Link>
        </div>

        {/* Mobile menu toggle */}
        <button
          type="button"
          onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
          className="md:hidden rounded-md p-2 text-text-muted hover:bg-surface-subtle hover:text-text focus:outline-none focus:ring-2 focus:ring-primary"
          aria-expanded={mobileMenuOpen}
          aria-label="Toggle navigation menu"
        >
          {mobileMenuOpen ? <X className="h-6 w-6" /> : <Menu className="h-6 w-6" />}
        </button>
      </div>

      {/* Mobile Drawer */}
      {mobileMenuOpen && (
        <div className="md:hidden border-b border-border bg-surface px-4 pt-2 pb-6 space-y-3 shadow-elevated">
          <nav className="flex flex-col space-y-1">
            {navItems.map((item) => (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setMobileMenuOpen(false)}
                className="rounded-md px-3 py-2 text-sm font-medium text-text hover:bg-surface-subtle"
              >
                {item.label}
              </Link>
            ))}
          </nav>
          <div className="pt-2 border-t border-border flex flex-col gap-2">
            <Link
              href="/upload"
              onClick={() => setMobileMenuOpen(false)}
              className="w-full inline-flex h-10 items-center justify-center gap-1.5 rounded-md bg-primary text-sm font-semibold text-primary-foreground shadow-subtle hover:bg-primary-hover"
            >
              <Sparkles className="h-4 w-4" />
              <span>Analyze New IPO</span>
            </Link>
          </div>
        </div>
      )}
    </header>
  );
};
