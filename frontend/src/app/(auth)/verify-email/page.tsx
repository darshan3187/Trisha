"use client";

import * as React from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { api, ApiException } from "@/lib/api";
import { STRINGS } from "@/lib/strings";
import { Card, CardHeader, CardTitle, CardDescription, CardContent, CardFooter } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { CheckCircle2, Mail, AlertTriangle } from "lucide-react";

export default function VerifyEmailPage() {
  return (
    <React.Suspense fallback={<div className="p-8 text-center text-xs text-text-muted">Loading verification...</div>}>
      <VerifyEmailContent />
    </React.Suspense>
  );
}

function VerifyEmailContent() {
  const searchParams = useSearchParams();
  const uidb64 = searchParams.get("uidb64");
  const token = searchParams.get("token");
  const registered = searchParams.get("registered");

  const [status, setStatus] = React.useState<"idle" | "verifying" | "success" | "error">("idle");
  const [errorMessage, setErrorMessage] = React.useState<string | null>(null);

  React.useEffect(() => {
    if (uidb64 && token) {
      setStatus("verifying");
      api.auth
        .verifyEmail({ uidb64, token })
        .then(() => setStatus("success"))
        .catch((err) => {
          setStatus("error");
          if (err instanceof ApiException) {
            setErrorMessage(err.message);
          } else {
            setErrorMessage("Verification link is invalid or has expired.");
          }
        });
    }
  }, [uidb64, token]);

  if (status === "verifying") {
    return (
      <Card className="text-center p-6 shadow-elevated">
        <CardContent className="space-y-4">
          <div className="h-10 w-10 mx-auto rounded-full bg-surface-subtle flex items-center justify-center animate-spin">
            <Mail className="h-5 w-5 text-primary" />
          </div>
          <h2 className="text-base font-bold text-text">Verifying your email...</h2>
          <p className="text-xs text-text-muted">Validating cryptographic verification token with server.</p>
        </CardContent>
      </Card>
    );
  }

  if (status === "success") {
    return (
      <Card className="text-center shadow-elevated">
        <CardHeader>
          <div className="h-12 w-12 mx-auto rounded-full bg-concern-low-surface text-concern-low-text flex items-center justify-center mb-2">
            <CheckCircle2 className="h-6 w-6" />
          </div>
          <CardTitle>Email Verified</CardTitle>
          <CardDescription>{STRINGS.auth.verifyEmailSuccess}</CardDescription>
        </CardHeader>
        <CardFooter className="justify-center">
          <Link href="/sign-in" className="w-full">
            <Button className="w-full">Proceed to Sign In</Button>
          </Link>
        </CardFooter>
      </Card>
    );
  }

  if (status === "error") {
    return (
      <Card className="text-center shadow-elevated">
        <CardHeader>
          <div className="h-12 w-12 mx-auto rounded-full bg-concern-high-surface text-concern-high-text flex items-center justify-center mb-2">
            <AlertTriangle className="h-6 w-6" />
          </div>
          <CardTitle>Verification Failed</CardTitle>
          <CardDescription>{errorMessage || "Link is invalid or has expired."}</CardDescription>
        </CardHeader>
        <CardFooter className="justify-center">
          <Link href="/sign-in" className="w-full">
            <Button variant="outline" className="w-full">Return to Sign In</Button>
          </Link>
        </CardFooter>
      </Card>
    );
  }

  return (
    <Card className="text-center shadow-elevated">
      <CardHeader>
        <div className="h-12 w-12 mx-auto rounded-full bg-surface-subtle flex items-center justify-center mb-2 border border-border">
          <Mail className="h-6 w-6 text-primary" />
        </div>
        <CardTitle>{STRINGS.auth.verifyEmailTitle}</CardTitle>
        <CardDescription>
          {registered
            ? "We sent a confirmation link to your registered email address. Please click the link to activate your access."
            : "Check your email for the verification link to proceed."}
        </CardDescription>
      </CardHeader>
      <CardFooter className="justify-center">
        <Link href="/sign-in" className="w-full">
          <Button variant="outline" className="w-full">Back to Sign In</Button>
        </Link>
      </CardFooter>
    </Card>
  );
}
