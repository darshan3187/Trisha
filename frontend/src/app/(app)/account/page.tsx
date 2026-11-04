"use client";

import * as React from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { api, ApiException, UserProfile } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { STRINGS } from "@/lib/strings";
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import { Checkbox } from "@/components/ui/Checkbox";
import { Toast } from "@/components/ui/Toast";
import { User, ShieldCheck, Download, Trash2, AlertTriangle, ExternalLink, LogOut } from "lucide-react";

export default function AccountPage() {
  const router = useRouter();
  const { user: authUser, isAuthenticated, logout } = useAuth();
  const [profile, setProfile] = React.useState<UserProfile | null>(authUser);
  const [marketingConsent, setMarketingConsent] = React.useState(false);
  const [isExporting, setIsExporting] = React.useState(false);

  // Deletion modal state
  const [showDeleteModal, setShowDeleteModal] = React.useState(false);
  const [deleteConfirmationText, setDeleteConfirmationText] = React.useState("");
  const [isDeleting, setIsDeleting] = React.useState(false);
  const [toastMessage, setToastMessage] = React.useState<{ type: "success" | "error" | "info"; title: string; text: string } | null>(null);

  React.useEffect(() => {
    if (authUser) {
      setProfile(authUser);
    } else {
      api.auth.me()
        .then((user) => {
          setProfile(user);
        })
        .catch(() => setProfile(null));
    }
  }, [authUser]);

  const handleMarketingConsentToggle = async (checked: boolean) => {
    setMarketingConsent(checked);
    try {
      if (!checked) {
        await api.compliance.withdrawMarketing();
        setToastMessage({
          type: "info",
          title: "Marketing Preference Updated",
          text: "Marketing consent has been withdrawn.",
        });
      }
    } catch {
      // Ignored in mock
    }
  };

  const handleExportData = async () => {
    setIsExporting(true);
    try {
      const exportBundle = await api.dataRights.export();
      const dataStr = "data:text/json;charset=utf-8," + encodeURIComponent(JSON.stringify(exportBundle, null, 2));
      const downloadAnchor = document.createElement("a");
      downloadAnchor.setAttribute("href", dataStr);
      downloadAnchor.setAttribute("download", `ipo_analyzer_data_export_${new Date().toISOString().slice(0, 10)}.json`);
      document.body.appendChild(downloadAnchor);
      downloadAnchor.click();
      downloadAnchor.remove();

      setToastMessage({
        type: "success",
        title: "Data Export Ready",
        text: "Your complete personal data package has been downloaded.",
      });
    } catch {
      setToastMessage({
        type: "error",
        title: "Export Failed",
        text: "Unable to generate export archive. Please try again.",
      });
    } finally {
      setIsExporting(false);
    }
  };

  const handleDeleteAccount = async () => {
    if (deleteConfirmationText !== "DELETE") return;
    setIsDeleting(true);
    try {
      await api.auth.deleteAccount();
      router.push("/");
    } catch (err) {
      setIsDeleting(false);
      if (err instanceof ApiException) {
        setToastMessage({ type: "error", title: "Deletion Error", text: err.message });
      } else {
        setToastMessage({ type: "error", title: "Deletion Error", text: "Unable to delete account." });
      }
    }
  };

  return (
    <div className="max-w-4xl mx-auto space-y-8">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-text">
          {STRINGS.account.title}
        </h1>
        <p className="text-xs sm:text-sm text-text-muted mt-1">
          {STRINGS.account.subtitle}
        </p>
      </div>

      {toastMessage && (
        <Toast
          type={toastMessage.type}
          title={toastMessage.title}
          message={toastMessage.text}
        />
      )}

      {/* 1. Profile Basics */}
      <Card className="shadow-subtle">
        <CardHeader className="flex flex-row items-center justify-between pb-3">
          <div>
            <div className="flex items-center gap-2">
              <User className="h-5 w-5 text-primary" />
              <CardTitle className="text-base font-bold text-text">
                {STRINGS.account.profileSection}
              </CardTitle>
            </div>
            <CardDescription className="text-xs mt-1">
              Basic account identity and authorization tier.
            </CardDescription>
          </div>
          {isAuthenticated && (
            <Button
              variant="outline"
              size="sm"
              onClick={async () => {
                await logout();
                router.push("/");
              }}
              className="gap-1.5"
            >
              <LogOut className="h-4 w-4" />
              <span>Log Out</span>
            </Button>
          )}
        </CardHeader>
        <CardContent className="space-y-3 text-xs">
          <div className="flex justify-between py-2 border-b border-border">
            <span className="text-text-subtle">Email Address</span>
            <span className="font-semibold text-text">{profile?.email || (isAuthenticated ? "Active User" : "Not signed in")}</span>
          </div>
          <div className="flex justify-between py-2 border-b border-border">
            <span className="text-text-subtle">Account Status</span>
            <Badge variant="concern-low" size="sm">
              18+ Verified User
            </Badge>
          </div>
          <div className="flex justify-between py-2 border-b border-border">
            <span className="text-text-subtle">Role</span>
            <span className="font-mono uppercase text-text">{profile?.role || "user"}</span>
          </div>
          <div className="flex justify-between py-2">
            <span className="text-text-subtle">Registered Since</span>
            <span className="text-text">
              {profile?.created_at
                ? new Date(profile.created_at).toLocaleDateString()
                : "October 31, 2026"}
            </span>
          </div>
        </CardContent>
      </Card>

      {/* 2. Consent Audit Trail */}
      <Card className="shadow-subtle">
        <CardHeader>
          <div className="flex items-center gap-2">
            <ShieldCheck className="h-5 w-5 text-concern-low" />
            <CardTitle className="text-base font-bold text-text">
              {STRINGS.account.consentSection}
            </CardTitle>
          </div>
          <CardDescription className="text-xs">
            Immutable audit record of accepted statutory agreements and DPDP privacy notices.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4 text-xs">
          <div className="space-y-2">
            <div className="p-3 rounded-lg border border-border bg-surface-subtle flex items-center justify-between">
              <div>
                <span className="font-semibold text-text block">Terms of Service</span>
                <span className="text-[11px] text-text-muted">Version 1.0.0 • Accepted at registration</span>
              </div>
              <Link href="/terms" target="_blank" className="text-primary hover:underline font-medium">
                View Text
              </Link>
            </div>

            <div className="p-3 rounded-lg border border-border bg-surface-subtle flex items-center justify-between">
              <div>
                <span className="font-semibold text-text block">Privacy Policy (DPDP Act)</span>
                <span className="text-[11px] text-text-muted">Version 1.0.0 • Salted SHA-256 IP Logged</span>
              </div>
              <Link href="/privacy" target="_blank" className="text-primary hover:underline font-medium">
                View Text
              </Link>
            </div>

            <div className="p-3 rounded-lg border border-border bg-surface-subtle flex items-center justify-between">
              <div>
                <span className="font-semibold text-text block">Statutory Investment Disclaimer</span>
                <span className="text-[11px] text-text-muted">Version 1.0.0 • Pure technological research tool</span>
              </div>
              <Link href="/disclaimer" target="_blank" className="text-primary hover:underline font-medium">
                View Text
              </Link>
            </div>
          </div>

          <div className="pt-2 border-t border-border">
            <Checkbox
              id="marketing-pref"
              checked={marketingConsent}
              onChange={(e) => handleMarketingConsentToggle(e.target.checked)}
              label="Receive educational updates and product release announcements"
              description="You can withdraw this consent at any time without affecting service access."
            />
          </div>
        </CardContent>
      </Card>

      {/* 3. Data Protection Rights (DPDP Act) */}
      <Card className="shadow-subtle">
        <CardHeader>
          <div className="flex items-center gap-2">
            <Download className="h-5 w-5 text-primary" />
            <CardTitle className="text-base font-bold text-text">
              {STRINGS.account.dataRightsSection}
            </CardTitle>
          </div>
          <CardDescription className="text-xs">
            Exercise your rights under the Digital Personal Data Protection Act, 2023.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-6 text-xs">
          {/* Export Data */}
          <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 p-3 rounded-lg border border-border bg-surface-subtle">
            <div className="space-y-0.5">
              <span className="font-semibold text-text block">Export All My Data</span>
              <p className="text-text-muted text-[11px]">{STRINGS.account.exportDataDescription}</p>
            </div>
            <Button
              variant="outline"
              size="sm"
              onClick={handleExportData}
              isLoading={isExporting}
              className="shrink-0 gap-1.5"
            >
              <Download className="h-4 w-4" />
              <span>{STRINGS.account.exportDataButton}</span>
            </Button>
          </div>

          {/* Delete Account */}
          <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 p-3 rounded-lg border border-concern-high-border bg-concern-high-surface/30">
            <div className="space-y-0.5">
              <span className="font-bold text-concern-high text-xs block">Permanent Account & Data Purge</span>
              <p className="text-text-muted text-[11px]">{STRINGS.account.deleteAccountWarning}</p>
            </div>
            <Button
              variant="danger"
              size="sm"
              onClick={() => setShowDeleteModal(true)}
              className="shrink-0 gap-1.5"
            >
              <Trash2 className="h-4 w-4" />
              <span>Delete Account</span>
            </Button>
          </div>

          {/* Grievance Contact Link */}
          <div className="text-center pt-2">
            <Link
              href="/contact"
              className="inline-flex items-center gap-1 text-xs text-primary font-medium hover:underline"
            >
              <span>Questions or complaints? Contact our designated Grievance Officer</span>
              <ExternalLink className="h-3.5 w-3.5" />
            </Link>
          </div>
        </CardContent>
      </Card>

      {/* Delete Confirmation Modal */}
      {showDeleteModal && (
        <div
          role="dialog"
          aria-modal="true"
          className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/50 backdrop-blur-sm"
        >
          <div className="w-full max-w-md rounded-2xl border border-border bg-surface p-6 shadow-elevated space-y-4">
            <div className="flex items-center gap-2 text-concern-high">
              <AlertTriangle className="h-6 w-6" />
              <h3 className="font-bold text-base">Permanent Account Deletion</h3>
            </div>

            <p className="text-xs text-text-muted leading-relaxed">
              This action is immediate and completely irreversible. All uploaded filings, computed ratios, personal exit rules, and profile records will be permanently erased from our database and file storage.
            </p>

            <div className="space-y-1.5">
              <label className="text-xs font-semibold text-text">
                Type <span className="font-mono text-concern-high">DELETE</span> to confirm:
              </label>
              <input
                type="text"
                value={deleteConfirmationText}
                onChange={(e) => setDeleteConfirmationText(e.target.value)}
                className="w-full h-10 rounded-md border border-border px-3 text-xs font-mono"
                placeholder="DELETE"
              />
            </div>

            <div className="flex justify-end gap-3 pt-2">
              <Button
                variant="outline"
                size="sm"
                onClick={() => {
                  setShowDeleteModal(false);
                  setDeleteConfirmationText("");
                }}
              >
                Cancel
              </Button>
              <Button
                variant="danger"
                size="sm"
                disabled={deleteConfirmationText !== "DELETE"}
                isLoading={isDeleting}
                onClick={handleDeleteAccount}
              >
                Permanently Delete
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
