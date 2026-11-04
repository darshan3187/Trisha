"use client";

import * as React from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { ApiException } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { STRINGS } from "@/lib/strings";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { FormField } from "@/components/ui/FormField";
import { Card, CardHeader, CardTitle, CardDescription, CardContent, CardFooter } from "@/components/ui/Card";
import { Toast } from "@/components/ui/Toast";

function SignInForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const nextUrl = searchParams.get("next") || "/upload";
  const { login } = useAuth();

  const [email, setEmail] = React.useState("");
  const [password, setPassword] = React.useState("");
  const [isLoading, setIsLoading] = React.useState(false);
  const [errorMessage, setErrorMessage] = React.useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMessage(null);
    setIsLoading(true);

    try {
      await login({ email, password });
      router.push(nextUrl);
    } catch (err) {
      if (err instanceof ApiException) {
        if (err.status === 429) {
          setErrorMessage("Too many login attempts. Please wait a moment and try again.");
        } else {
          setErrorMessage("Invalid email or password. Please verify your credentials.");
        }
      } else {
        setErrorMessage("Unable to connect to authentication service. Please try again.");
      }
    } finally {
      setIsLoading(false);
    }
  };

  const handleFillDemo = () => {
    setEmail("user_a@example.com");
    setPassword("ValidPassword123!");
    setErrorMessage(null);
  };

  return (
    <Card className="shadow-elevated">
      <CardHeader className="text-center">
        <CardTitle>{STRINGS.auth.signInTitle}</CardTitle>
        <CardDescription>{STRINGS.auth.signInSubtitle}</CardDescription>
      </CardHeader>
      <form onSubmit={handleSubmit}>
        <CardContent className="space-y-4">
          {errorMessage && (
            <Toast type="error" title="Sign In Error" message={errorMessage} />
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

          <FormField label={STRINGS.auth.passwordLabel} required>
            <Input
              type="password"
              autoComplete="current-password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </FormField>

          <div className="flex justify-between items-center text-xs">
            <button
              type="button"
              onClick={handleFillDemo}
              className="text-text-subtle hover:text-text underline text-[11px]"
            >
              Fill Test Credentials
            </button>
            <Link
              href="/forgot-password"
              className="text-primary hover:underline font-medium"
            >
              {STRINGS.auth.forgotPasswordLink}
            </Link>
          </div>
        </CardContent>

        <CardFooter className="flex flex-col space-y-3">
          <Button
            type="submit"
            className="w-full"
            isLoading={isLoading}
          >
            Sign In
          </Button>

          <p className="text-xs text-center text-text-muted">
            {STRINGS.auth.noAccountPrompt}{" "}
            <Link href="/sign-up" className="text-primary font-semibold hover:underline">
              Create an account
            </Link>
          </p>
        </CardFooter>
      </form>
    </Card>
  );
}

export default function SignInPage() {
  return (
    <React.Suspense fallback={<div className="p-8 text-center text-xs text-text-muted">Loading sign in...</div>}>
      <SignInForm />
    </React.Suspense>
  );
}
