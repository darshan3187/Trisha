"use client";

import * as React from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import { STRINGS } from "@/lib/strings";
import { Card, CardHeader, CardTitle, CardDescription, CardContent, CardFooter } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { FormField } from "@/components/ui/FormField";
import { Toast } from "@/components/ui/Toast";

export default function ForgotPasswordPage() {
  const [email, setEmail] = React.useState("");
  const [submitted, setSubmitted] = React.useState(false);
  const [isLoading, setIsLoading] = React.useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsLoading(true);

    try {
      await api.auth.passwordResetRequest(email);
    } catch {
      // Intentionally ignore error to prevent email enumeration
    } finally {
      setIsLoading(false);
      setSubmitted(true);
    }
  };

  return (
    <Card className="shadow-elevated">
      <CardHeader className="text-center">
        <CardTitle>{STRINGS.auth.forgotPasswordTitle}</CardTitle>
        <CardDescription>{STRINGS.auth.forgotPasswordSubtitle}</CardDescription>
      </CardHeader>

      {submitted ? (
        <CardContent className="space-y-4">
          <Toast
            type="info"
            title="Check Your Email"
            message="If an account is associated with this email address, you will receive password reset instructions within a few minutes."
          />
          <div className="pt-2 text-center">
            <Link href="/sign-in" className="text-xs text-primary font-semibold hover:underline">
              Return to Sign In
            </Link>
          </div>
        </CardContent>
      ) : (
        <form onSubmit={handleSubmit}>
          <CardContent className="space-y-4">
            <FormField label={STRINGS.auth.emailLabel} required>
              <Input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="name@example.com"
              />
            </FormField>
          </CardContent>

          <CardFooter className="flex flex-col space-y-3">
            <Button type="submit" className="w-full" isLoading={isLoading}>
              Send Reset Instructions
            </Button>
            <p className="text-xs text-center text-text-muted">
              Remember your password?{" "}
              <Link href="/sign-in" className="text-primary font-semibold hover:underline">
                Sign in
              </Link>
            </p>
          </CardFooter>
        </form>
      )}
    </Card>
  );
}
