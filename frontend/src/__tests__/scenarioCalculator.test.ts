import { describe, it, expect } from "vitest";
import { calculateScenario } from "@/lib/calculator";

describe("Scenario Calculator (Client Parity with Backend)", () => {
  it("computes standard positive listing gain scenario accurately", () => {
    const result = calculateScenario({
      issuePrice: 100,
      lotSize: 50,
      allottedLots: 2, // 100 shares total
      hypotheticalListingPrice: 120, // +20% gain
      estimatedTransactionCostPercent: 0.25,
    });

    expect(result.totalShares).toBe(100);
    expect(result.totalInvestmentINR).toBe(10000.0);
    expect(result.hypotheticalGrossProceedsINR).toBe(12000.0);
    // Costs = (10000 + 12000) * 0.0025 = 55.0
    expect(result.estimatedTransactionCostsINR).toBe(55.0);
    // Net PnL = 12000 - 10000 - 55 = 1945.0
    expect(result.hypotheticalNetProfitOrLossINR).toBe(1945.0);
    expect(result.hypotheticalGainOrLossPercent).toBe(20.0);
    expect(result.isPositive).toBe(true);
  });

  it("handles negative listing loss scenario correctly", () => {
    const result = calculateScenario({
      issuePrice: 200,
      lotSize: 25,
      allottedLots: 1, // 25 shares
      hypotheticalListingPrice: 180, // -10% drop
      estimatedTransactionCostPercent: 0.25,
    });

    expect(result.totalShares).toBe(25);
    expect(result.totalInvestmentINR).toBe(5000.0);
    expect(result.hypotheticalGrossProceedsINR).toBe(4500.0);
    expect(result.isPositive).toBe(false);
    expect(result.hypotheticalNetProfitOrLossINR).toBeLessThan(0);
  });

  it("handles edge case of zero shares or zero issue price safely", () => {
    const result = calculateScenario({
      issuePrice: 0,
      lotSize: 0,
      allottedLots: 0,
      hypotheticalListingPrice: 100,
    });

    expect(result.totalShares).toBe(0);
    expect(result.totalInvestmentINR).toBe(0);
    expect(result.hypotheticalNetProfitOrLossINR).toBe(0);
  });
});
