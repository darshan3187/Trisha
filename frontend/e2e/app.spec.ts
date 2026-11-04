/**
 * Playwright End-to-End Test Suite for IPO Analyzer Application Screens.
 *
 * Scenarios covered:
 * 1. User Signup with Mandatory 18+ Age & Multi-Checkbox Consent Verification
 * 2. Prospectus Upload & Pipeline Status Polling
 * 3. Opening Report, Scorecard Mode Verification & Citation Drawer Inspection
 * 4. User-Defined Pre-Listing Exit Rule Formulation & Scenario Calculator
 * 5. Data Subject Rights: Data Export & Account Deletion (DPDP Act)
 *
 * Execution note: These tests are written to run against localhost:3000 with mock/real backend.
 */

import { test, expect } from "@playwright/test";

test.describe("IPO Analyzer App E2E Flow", () => {
  test("1. Sign up enforces 18+ age and separate legal consents", async ({ page }) => {
    await page.goto("/sign-up");

    await page.fill('input[type="email"]', "investor_test@example.com");
    await page.fill('input[type="password"]', "SecurePass123!");

    // Attempt submit without consents
    await page.click('button:has-text("Create Account")');
    await expect(page.locator("text=Consent Required")).toBeVisible();

    // Check age gate
    await page.check('input#confirm-age');
    await page.click('button:has-text("Create Account")');
    await expect(page.locator("text=Consent Required")).toBeVisible();

    // Check all mandatory consents
    await page.check('input#accept-terms');
    await page.check('input#accept-privacy');
    await page.check('input#accept-disclaimer');

    await page.click('button:has-text("Create Account")');
    await expect(page).toHaveURL(/.*verify-email/);
  });

  test("2. Upload prospectus and monitor pipeline progress", async ({ page }) => {
    await page.goto("/upload");

    // Upload sample PDF
    const fileChooserPromise = page.waitForEvent("filechooser");
    await page.click("text=Select or drop prospectus PDF");
    const fileChooser = await fileChooserPromise;
    await fileChooser.setFiles({
      name: "AlphaTech_DRHP_Oct2026.pdf",
      mimeType: "application/pdf",
      buffer: Buffer.from("%PDF-1.4 sample test prospectus buffer"),
    });

    await expect(page.locator("text=Document Selected")).toBeVisible();
    await page.click('button:has-text("Begin Document Analysis")');

    await expect(page).toHaveURL(/.*documents\/.*/);
    await expect(page.locator("text=Document Processing Status")).toBeVisible();
  });

  test("3. Open analysis report and inspect page citation drawer", async ({ page }) => {
    await page.goto("/reports/rep_01j7sampledrhp000000000001");

    await expect(page.locator("h1:has-text('Alpha Technologies Solutions Ltd')")).toBeVisible();
    await expect(page.locator("text=P/E Multiple")).toBeVisible();

    // Click citation chip on metric
    await page.click('button:has-text("P. 88")');
    await expect(page.locator("text=Prospectus Evidence Inspector")).toBeVisible();
    await expect(page.locator("text=Verifying cited claims against source filing")).toBeVisible();

    // Close citation drawer
    await page.keyboard.press("Escape");
    await expect(page.locator("text=Prospectus Evidence Inspector")).not.toBeVisible();
  });

  test("4. Define personal exit rule and calculate scenario simulation", async ({ page }) => {
    await page.goto("/planner/doc_01j7sampledrhp000000000001");

    await expect(page.locator("text=Pre-Listing Exit Rule Planner")).toBeVisible();
    await expect(page.locator("text=Hypothetical Scenario Simulation")).toBeVisible();

    // Adjust hypothetical price
    await page.fill('input[value="380"]', "400");
    await expect(page.locator("text=Shares Allotted")).toBeVisible();

    // Fill rule note and save
    await page.fill('textarea', "Re-evaluate post first quarterly results.");
    await page.click('button:has-text("Save Pre-Listing Rule")');
    await expect(page.locator("text=saved successfully")).toBeVisible();
  });

  test("5. Export personal data archive and delete account", async ({ page }) => {
    await page.goto("/account");

    await expect(page.locator("text=Account Settings & Data Rights")).toBeVisible();

    // Trigger export
    await page.click('button:has-text("Export My Data")');
    await expect(page.locator("text=Data Export Ready")).toBeVisible();

    // Open deletion modal
    await page.click('button:has-text("Delete Account")');
    await expect(page.locator("text=Permanent Account Deletion")).toBeVisible();

    // Type confirmation
    await page.fill('input[placeholder="DELETE"]', "DELETE");
    await page.click('button:has-text("Permanently Delete")');
    await expect(page).toHaveURL("/");
  });
});
