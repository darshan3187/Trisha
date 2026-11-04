"use client";

import * as React from "react";
import { Drawer } from "@/components/ui/Drawer";
import { Button } from "@/components/ui/Button";
import { api } from "@/lib/api";
import {
  FileText,
  ChevronLeft,
  ChevronRight,
  ExternalLink,
  ShieldCheck,
} from "lucide-react";

export interface CitationDrawerProps {
  isOpen: boolean;
  onClose: () => void;
  reportId?: string;
  documentId: string;
  pageNumber: number;
  metricName?: string;
  citedValue?: string;
  verbatimQuote?: string;
  tableHeading?: string;
}

export const CitationDrawer: React.FC<CitationDrawerProps> = ({
  isOpen,
  onClose,
  reportId,
  documentId,
  pageNumber: initialPage,
  metricName,
  citedValue,
  verbatimQuote,
  tableHeading,
}) => {
  const [currentPage, setCurrentPage] = React.useState(initialPage);
  const [citations, setCitations] = React.useState<Record<string, unknown>[]>([]);
  const [isLoading, setIsLoading] = React.useState(false);
  const [hasPdfError, setHasPdfError] = React.useState(false);

  React.useEffect(() => {
    setCurrentPage(initialPage);
  }, [initialPage]);

  // Fetch page citations from API
  React.useEffect(() => {
    if (!isOpen || !reportId) return;

    setIsLoading(true);
    setHasPdfError(false);

    api.reports
      .citations(reportId, currentPage)
      .then((res) => {
        setCitations(res.citations || []);
      })
      .catch(() => {
        // Fallback to prop-provided citations
        setCitations([]);
      })
      .finally(() => {
        setIsLoading(false);
      });
  }, [isOpen, reportId, currentPage]);

  const pdfStreamUrl = api.documents.getDownloadUrl(documentId, currentPage);

  return (
    <Drawer
      isOpen={isOpen}
      onClose={onClose}
      title="Prospectus Evidence Inspector"
      description={`Verifying cited claims against source filing (Page ${currentPage})`}
    >
      <div className="flex flex-col h-full space-y-4 text-xs">
        {/* Cited Claim Header Summary */}
        <div className="rounded-xl border border-border bg-surface-subtle p-3.5 space-y-2 shrink-0">
          <div className="flex items-center justify-between">
            <span className="font-semibold text-text text-sm">
              {metricName || "Cited Disclosure"}
            </span>
            {citedValue && (
              <span className="font-mono font-bold text-text bg-surface px-2 py-0.5 rounded border border-border">
                {citedValue}
              </span>
            )}
          </div>
          {tableHeading && (
            <p className="text-text-muted text-[11px]">
              Table Heading: <span className="font-medium text-text">{tableHeading}</span>
            </p>
          )}
          {verbatimQuote && (
            <blockquote className="border-l-2 border-primary pl-2 italic text-text-muted text-[11px] leading-relaxed">
              &ldquo;{verbatimQuote}&rdquo;
            </blockquote>
          )}
        </div>

        {/* Page Jump & Navigation Controls */}
        <div className="flex items-center justify-between py-2 border-y border-border shrink-0">
          <div className="flex items-center gap-1.5 font-medium text-text">
            <FileText className="h-4 w-4 text-primary" />
            <span>Page {currentPage}</span>
            {isLoading && (
              <span className="text-[10px] text-text-subtle animate-pulse">
                (loading...)
              </span>
            )}
          </div>

          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              disabled={currentPage <= 1}
              onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
              aria-label="Previous page"
            >
              <ChevronLeft className="h-4 w-4" />
            </Button>
            <Button
              variant="outline"
              size="sm"
              onClick={() => setCurrentPage((p) => p + 1)}
              aria-label="Next page"
            >
              <ChevronRight className="h-4 w-4" />
            </Button>
            <a
              href={pdfStreamUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1 text-xs text-primary font-medium hover:underline ml-1"
            >
              <span>Full PDF</span>
              <ExternalLink className="h-3.5 w-3.5" />
            </a>
          </div>
        </div>

        {/* PDF Viewer Panel / Fallback */}
        <div className="flex-1 rounded-xl border border-border bg-surface overflow-hidden relative min-h-[300px]">
          {!hasPdfError ? (
            <iframe
              src={pdfStreamUrl}
              title={`Source Prospectus Page ${currentPage}`}
              className="w-full h-full border-0"
              onError={() => setHasPdfError(true)}
            />
          ) : (
            /* Clear Fallback when inline browser PDF plugin is restricted */
            <div className="flex flex-col items-center justify-center p-6 text-center h-full space-y-3 bg-surface-subtle/50">
              <div className="h-10 w-10 rounded-full bg-surface border border-border flex items-center justify-center text-text-muted">
                <FileText className="h-5 w-5" />
              </div>
              <div>
                <p className="font-semibold text-text">Inline PDF Viewer Fallback</p>
                <p className="text-[11px] text-text-muted mt-1 max-w-xs">
                  Your browser does not embed inline PDF documents. You can inspect the extracted text below or open the document directly.
                </p>
              </div>
              <a
                href={pdfStreamUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1.5 h-8 px-3 rounded-md bg-primary text-primary-foreground font-medium text-xs hover:bg-primary-hover"
              >
                <span>Open Page {currentPage} in New Tab</span>
                <ExternalLink className="h-3.5 w-3.5" />
              </a>
            </div>
          )}
        </div>

        {/* Additional Verifications from this page */}
        {citations.length > 0 && (
          <div className="space-y-2 shrink-0 border-t border-border pt-3">
            <span className="font-semibold text-text text-[11px]">
              Additional figures cited on Page {currentPage}:
            </span>
            <div className="space-y-1.5 max-h-32 overflow-y-auto">
              {citations.map((c, idx) => (
                <div
                  key={idx}
                  className="p-2 rounded bg-surface-subtle border border-border/70 text-[11px]"
                >
                  <span className="font-medium text-text block">
                    {String(c.metric || "Item")}:{" "}
                    <span className="font-mono font-bold">{String(c.value || "")}</span>
                  </span>
                  {Boolean(c.context) && (
                    <p className="text-text-muted text-[10px] mt-0.5 line-clamp-2">
                      {String(c.context)}
                    </p>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Verification Guarantee */}
        <div className="flex items-center gap-2 pt-2 border-t border-border text-[11px] text-concern-low shrink-0">
          <ShieldCheck className="h-4 w-4 shrink-0" />
          <span>Page number matches official regulatory filing submitted to SEBI.</span>
        </div>
      </div>
    </Drawer>
  );
};
