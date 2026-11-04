"use client";

import * as React from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { api, ApiException } from "@/lib/api";
import { STRINGS } from "@/lib/strings";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { FormField } from "@/components/ui/FormField";
import { Checkbox } from "@/components/ui/Checkbox";
import { Card, CardHeader, CardTitle, CardDescription, CardContent, CardFooter } from "@/components/ui/Card";
import { Toast } from "@/components/ui/Toast";

export default function SignUpPage() {
  const router = useRouter();
  const [email, setEmail] = React.useState("");
  const [password, setPassword] = React.useState("");

  // Consent states - none pre-ticked!
  const [confirmAge, setConfirmAge] = React.useState(false);
  const [acceptTerms, setAcceptTerms] = React.useState(false);
  const [acceptPrivacy, setAcceptPrivacy] = React.useState(false);
  const [acceptDisclaimer, setAcceptDisclaimer] = React.useState(false);
  const [marketingConsent, setMarketingConsent] = React.useState(false);

  const [isLoading, setIsLoading] = React.useState(false);
  const [errorMessage, setErrorMessage] = React.useState<string | null>(null);
  const [validationError, setValidationError] = React.useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMessage(null);
    setValidationError(null);

    // Client-side mandatory consent verification
    if (!confirmAge) {
      setValidationError("You must confirm you are at least 18 years of age to access this service.");
      return;
    }
    if (!acceptTerms) {
      setValidationError("You must accept the Terms of Service.");
      return;
    }
    if (!acceptPrivacy) {
      setValidationError("You must accept the Privacy Policy.");
      return;
    }
    if (!acceptDisclaimer) {
      setValidationError("You must accept the Statutory Investment Disclaimer.");
      return;
    }

    setIsLoading(true);

    try {
      await api.auth.register({
        email,
        password,
        confirm_age_18: confirmAge,
        accept_terms: acceptTerms,
        accept_privacy: acceptPrivacy,
        accept_disclaimer: acceptDisclaimer,
        marketing_consent: marketingConsent,
      });

      router.push("/verify-email?registered=true");
    } catch (err) {
      if (err instanceof ApiException) {
        if (err.errors && Object.keys(err.errors).length > 0) {
          const firstKey = Object.keys(err.errors)[0];
          setErrorMessage(err.errors[firstKey][0]);
        } else {
          setErrorMessage(err.message || "Registration could not be completed. Please check your details.");
        }
      } else {
        setErrorMessage("Network connection error. Please try again.");
      }
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <Card className="shadow-elevated">
      <CardHeader className="text-center">
        <CardTitle>{STRINGS.auth.signUpTitle}</CardTitle>
        <CardDescription>{STRINGS.auth.signUpSubtitle}</CardDescription>
      </CardHeader>
      <form onSubmit={handleSubmit}>
        <CardContent className="space-y-4">
          {errorMessage && (
            <Toast type="error" title="Registration Error" message={errorMessage} />
          )}
          {validationError && (
            <Toast type="warning" title="Consent Required" message={validationError} />
          )}

          <FormField label={STRINGS.auth.emailLabel} required>
            <Input
              type="email"
              autoComplete="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="name@example.com"
            />
          </FormField>

          <FormField
            label={STRINGS.auth.passwordLabel}
            hint="Minimum 8 characters with at least one number."
            required
          >
            <Input
              type="password"
              autoComplete="new-password"
              required
              minLength={8}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </FormField>

          {/* Statutory Consent Checkboxes - Not pre-ticked */}
          <div className="pt-2 border-t border-border space-y-3 text-xs">
            <Checkbox
              id="confirm-age"
              checked={confirmAge}
              onChange={(e) => setConfirmAge(e.target.checked)}
              label={STRINGS.auth.ageConsentLabel}
              description={STRINGS.auth.ageConsentHint}
            />

            <Checkbox
              id="accept-terms"
              checked={acceptTerms}
              onChange={(e) => setAcceptTerms(e.target.checked)}
              label={
                <span>
                  I accept the{" "}
                  <Link href="/terms" target="_blank" className="text-primary underline">
                    Terms of Service (v1.0.0)
                  </Link>
                </span>
              }
            />

            <Checkbox
              id="accept-privacy"
              checked={acceptPrivacy}
              onChange={(e) => setAcceptPrivacy(e.target.checked)}
              label={
                <span>
                  I accept the{" "}
                  <Link href="/privacy" target="_blank" className="text-primary underline">
                    Privacy Policy (DPDP Act, v1.0.0)
                  </Link>
                </span>
              }
            />

            <Checkbox
              id="accept-disclaimer"
              checked={acceptDisclaimer}
              onChange={(e) => setAcceptDisclaimer(e.target.checked)}
              label={
                <span>
                  I acknowledge the{" "}
                  <Link href="/disclaimer" target="_blank" className="text-primary underline">
                    Statutory Investment Disclaimer
                  </Link>
                  {" "}(non-advisory research tool)
                </span>
              }
            />

            {/* Optional Marketing Consent */}
            <div className="pt-1 border-t border-border/60">
              <Checkbox
                id="marketing-consent"
                checked={marketingConsent}
                onChange={(e) => setMarketingConsent(e.target.checked)}
                label={STRINGS.auth.marketingConsentLabel}
              />
            </div>
          </div>
        </CardContent>

        <CardFooter className="flex flex-col space-y-3">
          <Button
            type="submit"
            className="w-full"
            isLoading={isLoading}
          >
            Create Account
          </Button>

          <p className="text-xs text-center text-text-muted">
            {STRINGS.auth.hasAccountPrompt}{" "}
            <Link href="/sign-in" className="text-primary font-semibold hover:underline">
              Sign in
            </Link>
          </p>
        </CardFooter>
      </form>
    </Card>
  );
}
