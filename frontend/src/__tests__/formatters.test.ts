import { describe, it, expect } from "vitest";
import { formatFinancialValue, calculateYoYGrowth, formatShares } from "../lib/formatters";

describe("Financial Value Formatter", () => {
  it("correctly converts INR Million to INR Crore with thousands separators", () => {
    const res = formatFinancialValue(1468853.0, "INR million");
    expect(res.isAvailable).toBe(true);
    expect(res.formatted).toBe("₹1,46,885.3 Cr");
    expect(res.unitLabel).toBe("INR Crore");
    expect(res.secondaryNote).toBe("₹14,68,853 Million");
  });

  it("formats INR Crore cleanly with currency symbol and commas", () => {
    const res = formatFinancialValue(1420.5, "INR Crore");
    expect(res.isAvailable).toBe(true);
    expect(res.formatted).toBe("₹1,420.50 Cr");
    expect(res.unitLabel).toBe("INR Crore");
  });

  it("formats raw nominal Rupees converting to Crores when >= 1 Crore", () => {
    const res = formatFinancialValue(775607000.0, "INR");
    expect(res.isAvailable).toBe(true);
    expect(res.formatted).toBe("₹77.56 Cr");
    expect(res.unitLabel).toBe("INR Crore");
  });

  it("handles missing, null, or empty values with explicit 'Not available in the source'", () => {
    expect(formatFinancialValue(null).formatted).toBe("Not available in the source");
    expect(formatFinancialValue(undefined).formatted).toBe("Not available in the source");
    expect(formatFinancialValue("").formatted).toBe("Not available in the source");
  });

  it("handles unstated DRHP placeholders like [•] without error", () => {
    const res = formatFinancialValue("[•]", "INR Lakh");
    expect(res.isAvailable).toBe(false);
    expect(res.formatted).toBe("To be determined in RHP");
  });
});

describe("YoY Growth Calculator", () => {
  it("calculates positive growth accurately", () => {
    const res = calculateYoYGrowth(1468853.0, 1282184.0);
    expect(res.isAvailable).toBe(true);
    expect(res.isPositive).toBe(true);
    expect(res.formatted).toBe("+14.6%");
  });

  it("handles missing historical period safely", () => {
    const res = calculateYoYGrowth(1468853.0, null);
    expect(res.isAvailable).toBe(false);
    expect(res.formatted).toBe("Not available in the source");
  });
});

describe("Share Formatter", () => {
  it("formats share count with Indian commas", () => {
    expect(formatShares(17000000)).toBe("1,70,00,000 Shares");
  });
});
