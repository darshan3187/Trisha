"use client";

import * as React from "react";
import { useRouter } from "next/navigation";
import { api, ApiException } from "@/lib/api";
import { Dropzone } from "@/components/ui/Dropzone";
import { Button } from "@/components/ui/Button";
import { FormField } from "@/components/ui/FormField";
import { Input } from "@/components/ui/Input";
import { Card, CardHeader, CardTitle, CardDescription, CardContent, CardFooter } from "@/components/ui/Card";
import { Toast } from "@/components/ui/Toast";
import { Badge } from "@/components/ui/Badge";
import { FileCheck, ShieldAlert, Sparkles, UploadCloud } from "lucide-react";

export default function UploadPage() {
  const router = useRouter();
  const [selectedFile, setSelectedFile] = React.useState<File | null>(null);
  const [documentType, setDocumentType] = React.useState<"DRHP" | "RHP">("DRHP");
  const [companyName, setCompanyName] = React.useState("");
  const [scoringMode, setScoringMode] = React.useState<"facts_only" | "full">("facts_only");

  const [isUploading, setIsUploading] = React.useState(false);
  const [errorMessage, setErrorMessage] = React.useState<string | null>(null);
  const [clientError, setClientError] = React.useState<string | null>(null);

  const handleFileSelect = (file: File) => {
    setClientError(null);
    setErrorMessage(null);

    // 1. Validate MIME type or file extension
    const isPdf =
      file.type === "application/pdf" ||
      file.name.toLowerCase().endsWith(".pdf");
    if (!isPdf) {
      setClientError("Selected file must be a valid PDF document (.pdf).");
      return;
    }

    // 2. Validate maximum file size (50 MB)
    const maxSizeBytes = 50 * 1024 * 1024;
    if (file.size > maxSizeBytes) {
      setClientError(
        `File size (${(file.size / (1024 * 1024)).toFixed(1)} MB) exceeds the 50 MB threshold.`
      );
      return;
    }

    setSelectedFile(file);

    // Auto-detect DRHP vs RHP from file name
    const upperName = file.name.toUpperCase();
    if (upperName.includes("RHP") && !upperName.includes("DRHP")) {
      setDocumentType("RHP");
    } else {
      setDocumentType("DRHP");
    }

    // Infer candidate company name from clean filename
    const inferred = file.name
      .replace(/[-_]/g, " ")
      .replace(/\.pdf$/i, "")
      .replace(/\b(DRHP|RHP|DRAFT|PROSPECTUS|FILING|FINAL)\b/gi, "")
      .trim();
    if (inferred && !companyName) {
      setCompanyName(inferred);
    }
  };

  const handleUploadSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedFile) return;

    setErrorMessage(null);
    setClientError(null);
    setIsUploading(true);

    try {
      const formData = new FormData();
      formData.append("file", selectedFile);
      formData.append("document_type", documentType);
      if (companyName.trim()) {
        formData.append("company_name", companyName.trim());
      }

      // 1. Upload Document (open to all visitors without account)
      const doc = await api.documents.upload(formData);

      // 2. Trigger asynchronous analysis pipeline
      await api.analysis.start(doc.id, scoringMode);

      // 3. Route to real-time status tracker
      router.push(`/documents/${doc.id}`);
    } catch (err) {
      if (err instanceof ApiException) {
        setErrorMessage(err.message || "Failed to upload document. Please check file format.");
      } else {
        setErrorMessage("Network error during document upload. Please try again.");
      }
    } finally {
      setIsUploading(false);
    }
  };

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      {/* Header */}
      <div>
        <div className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-primary/10 text-primary text-xs font-semibold mb-2">
          <Sparkles className="h-3.5 w-3.5" />
          <span>Public Research Engine</span>
        </div>
        <h1 className="text-3xl font-extrabold tracking-tight text-text">
          Analyze an IPO Prospectus
        </h1>
        <p className="text-sm text-text-muted mt-1 leading-relaxed">
          Upload any official Indian Draft Red Herring Prospectus (DRHP) or Red Herring Prospectus (RHP) in PDF format. Free and accessible without an account.
        </p>
      </div>

      {clientError && (
        <Toast type="error" title="File Validation Failed" message={clientError} />
      )}
      {errorMessage && (
        <Toast type="error" title="Analysis Error" message={errorMessage} />
      )}

      {/* Upload Dropzone */}
      <Card className="shadow-subtle">
        <CardContent className="pt-6">
          <Dropzone
            onFileSelect={handleFileSelect}
            maxSizeMB={50}
          />
        </CardContent>
      </Card>

      {/* Parameters & Submission Form */}
      {selectedFile && (
        <Card className="shadow-subtle animate-in fade-in duration-200">
          <CardHeader>
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <FileCheck className="h-5 w-5 text-concern-low" />
                <CardTitle className="text-base font-bold text-text">
                  Filing Specifications
                </CardTitle>
              </div>
              <Badge variant="outline">
                {(selectedFile.size / (1024 * 1024)).toFixed(2)} MB
              </Badge>
            </div>
            <CardDescription className="text-xs">
              Selected file: <span className="font-mono text-text">{selectedFile.name}</span>
            </CardDescription>
          </CardHeader>

          <form onSubmit={handleUploadSubmit}>
            <CardContent className="space-y-5">
              <FormField
                label="Company Name"
                hint="The company name extracted or inferred from the prospectus filename."
              >
                <Input
                  value={companyName}
                  onChange={(e) => setCompanyName(e.target.value)}
                  placeholder="e.g. Acme Technologies Limited"
                />
              </FormField>

              <div>
                <label className="text-xs font-semibold text-text block mb-1.5">
                  Prospectus Document Stage
                </label>
                <div className="grid grid-cols-2 gap-3">
                  <button
                    type="button"
                    onClick={() => setDocumentType("DRHP")}
                    className={`flex flex-col items-start p-3 rounded-lg border text-left transition-all ${
                      documentType === "DRHP"
                        ? "border-primary bg-primary/5 ring-1 ring-primary"
                        : "border-border bg-surface hover:bg-surface-subtle"
                    }`}
                  >
                    <div className="flex items-center justify-between w-full">
                      <span className="text-xs font-bold text-text">DRHP</span>
                      <span className="text-[10px] text-text-muted">Draft</span>
                    </div>
                    <span className="text-[11px] text-text-muted mt-1 leading-snug">
                      Draft Red Herring Prospectus filed with SEBI for public comments. Price band is typically unstated.
                    </span>
                  </button>

                  <button
                    type="button"
                    onClick={() => setDocumentType("RHP")}
                    className={`flex flex-col items-start p-3 rounded-lg border text-left transition-all ${
                      documentType === "RHP"
                        ? "border-primary bg-primary/5 ring-1 ring-primary"
                        : "border-border bg-surface hover:bg-surface-subtle"
                    }`}
                  >
                    <div className="flex items-center justify-between w-full">
                      <span className="text-xs font-bold text-text">RHP</span>
                      <span className="text-[10px] text-text-muted">Final Issue</span>
                    </div>
                    <span className="text-[11px] text-text-muted mt-1 leading-snug">
                      Red Herring Prospectus containing final issue price band, dates, and finalized lot sizes.
                    </span>
                  </button>
                </div>
              </div>

              <div>
                <label className="text-xs font-semibold text-text block mb-1.5">
                  Scoring & Analysis Mode
                </label>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <label
                    className={`flex items-start gap-2.5 p-3 rounded-lg border cursor-pointer transition-all ${
                      scoringMode === "facts_only"
                        ? "border-primary bg-primary/5 ring-1 ring-primary"
                        : "border-border bg-surface hover:bg-surface-subtle"
                    }`}
                  >
                    <input
                      type="radio"
                      name="scoring_mode"
                      value="facts_only"
                      checked={scoringMode === "facts_only"}
                      onChange={() => setScoringMode("facts_only")}
                      className="mt-0.5"
                    />
                    <div>
                      <span className="text-xs font-semibold text-text block">Facts Only (Recommended)</span>
                      <span className="text-[11px] text-text-muted mt-0.5 block leading-relaxed">
                        Pure factual financial metrics, restated statements, and exact page citations.
                      </span>
                    </div>
                  </label>

                  <label
                    className={`flex items-start gap-2.5 p-3 rounded-lg border cursor-pointer transition-all ${
                      scoringMode === "full"
                        ? "border-primary bg-primary/5 ring-1 ring-primary"
                        : "border-border bg-surface hover:bg-surface-subtle"
                    }`}
                  >
                    <input
                      type="radio"
                      name="scoring_mode"
                      value="full"
                      checked={scoringMode === "full"}
                      onChange={() => setScoringMode("full")}
                      className="mt-0.5"
                    />
                    <div>
                      <span className="text-xs font-semibold text-text block">Full Concern Bands</span>
                      <span className="text-[11px] text-text-muted mt-0.5 block leading-relaxed">
                        Includes qualitative concern bands across five dimensions. Zero overall verdict score.
                      </span>
                    </div>
                  </label>
                </div>
              </div>

              <div className="rounded-lg bg-surface-subtle p-3 border border-border text-xs text-text-muted flex items-start gap-2.5">
                <ShieldAlert className="h-4 w-4 text-concern-low shrink-0 mt-0.5" />
                <span>
                  All calculations follow Python Decimal precision grounded strictly in the uploaded document. Zero return promises or speculative tips are generated.
                </span>
              </div>
            </CardContent>

            <CardFooter className="flex flex-col sm:flex-row justify-between items-center gap-3 border-t border-border pt-4">
              <span className="text-xs text-text-muted">
                No sign-in or account required • Processing starts immediately
              </span>
              <Button
                type="submit"
                isLoading={isUploading}
                className="w-full sm:w-auto gap-2"
              >
                <UploadCloud className="h-4 w-4" />
                <span>Start Deterministic Analysis</span>
              </Button>
            </CardFooter>
          </form>
        </Card>
      )}
    </div>
  );
}
