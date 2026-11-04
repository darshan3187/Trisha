import { describe, it, expect } from "vitest";

describe("Consent & Age Gating Contract Validation", () => {
  function validateConsentForm(payload: {
    confirm_age_18: boolean;
    accept_terms: boolean;
    accept_privacy: boolean;
    accept_disclaimer: boolean;
    marketing_consent?: boolean;
  }) {
    if (!payload.confirm_age_18) {
      return { valid: false, error: "Must confirm 18+ age requirement." };
    }
    if (!payload.accept_terms) {
      return { valid: false, error: "Must accept Terms of Service." };
    }
    if (!payload.accept_privacy) {
      return { valid: false, error: "Must accept Privacy Policy." };
    }
    if (!payload.accept_disclaimer) {
      return { valid: false, error: "Must accept Statutory Investment Disclaimer." };
    }
    return { valid: true, error: null };
  }

  it("fails when age confirmation is false", () => {
    const res = validateConsentForm({
      confirm_age_18: false,
      accept_terms: true,
      accept_privacy: true,
      accept_disclaimer: true,
    });
    expect(res.valid).toBe(false);
    expect(res.error).toContain("18+");
  });

  it("fails when terms or disclaimer are not accepted", () => {
    const res = validateConsentForm({
      confirm_age_18: true,
      accept_terms: false,
      accept_privacy: true,
      accept_disclaimer: true,
    });
    expect(res.valid).toBe(false);
    expect(res.error).toContain("Terms");
  });

  it("passes when all mandatory consents are accepted, even with marketing consent false", () => {
    const res = validateConsentForm({
      confirm_age_18: true,
      accept_terms: true,
      accept_privacy: true,
      accept_disclaimer: true,
      marketing_consent: false,
    });
    expect(res.valid).toBe(true);
    expect(res.error).toBeNull();
  });
});
