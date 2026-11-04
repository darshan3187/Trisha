import { describe, it, expect } from "vitest";
import { STRINGS } from "../lib/strings";

// Test helper matching the dynamic report extraction logic
function extractMetricValue(
  metric: unknown,
  fallback: string = STRINGS.common.notAvailable
): {
  display: string;
  num: number | null;
  unit?: string;
  page?: number;
  note?: string;
} {
  if (metric === null || metric === undefined) {
    return { display: fallback, num: null };
  }

  if (typeof metric === "object") {
    const m = metric as Record<string, unknown>;
    const val = m.value;
    const unit = typeof m.unit === "string" ? m.unit : undefined;
    const note = typeof m.note === "string" ? m.note : undefined;
    const inputs = Array.isArray(m.inputs_used) ? m.inputs_used : [];
    const firstInputWithPage = inputs.find((i: { page?: unknown }) => typeof i?.page === "number") as { page?: number } | undefined;
    const page = firstInputWithPage?.page ?? (typeof m.page === "number" ? m.page : undefined);

    if (val === null || val === undefined) {
      return {
        display: note || fallback,
        num: null,
        unit,
        page,
        note,
      };
    }

    const n = Number(val);
    const isValidNum = !isNaN(n) && val !== "";
    const displayVal = isValidNum ? String(val) : String(val);

    return {
      display: unit
        ? `${displayVal}${unit.startsWith("%") || unit.startsWith("x") ? unit : ` ${unit}`}`
        : displayVal,
      num: isValidNum ? n : null,
      unit,
      page,
      note,
    };
  }

  const n = Number(metric);
  const isValidNum = !isNaN(n) && metric !== "";
  return {
    display: String(metric),
    num: isValidNum ? n : null,
  };
}

describe("Dynamic Report Data Extraction & Missing State Handling", () => {
  it("correctly extracts rich MetricResult object with units and citation page", () => {
    const richMetric = {
      metric_id: "M-DE-01",
      name: "Debt-to-Equity Ratio",
      value: "0.32",
      unit: "",
      inputs_used: [
        { field_name: "total_borrowings", raw_value: 500, page: 36 },
        { field_name: "net_worth", raw_value: 1500, page: 36 },
      ],
    };

    const extracted = extractMetricValue(richMetric);
    expect(extracted.display).toBe("0.32");
    expect(extracted.num).toBe(0.32);
    expect(extracted.page).toBe(36);
  });

  it("handles DRHP undetermined price band with note instead of fabricated numbers", () => {
    const drhpPriceBandMetric = {
      metric_id: "M-PE-DILUTED",
      name: "Price-to-Earnings Ratio",
      value: null,
      unit: "x",
      note: "Price undetermined in DRHP (to be announced in RHP)",
      inputs_used: [
        { field_name: "issue_price", raw_value: null },
        { field_name: "diluted_eps", raw_value: 12.5, page: 88 },
      ],
    };

    const extracted = extractMetricValue(drhpPriceBandMetric);
    expect(extracted.num).toBeNull();
    expect(extracted.display).toBe("Price undetermined in DRHP (to be announced in RHP)");
    expect(extracted.note).toBe("Price undetermined in DRHP (to be announced in RHP)");
  });

  it("returns explicit 'Not available in this document' when metric is missing or null", () => {
    const extractedNull = extractMetricValue(null);
    expect(extractedNull.display).toBe(STRINGS.common.notAvailable);
    expect(extractedNull.num).toBeNull();

    const extractedUndefined = extractMetricValue(undefined);
    expect(extractedUndefined.display).toBe(STRINGS.common.notAvailable);
    expect(extractedUndefined.num).toBeNull();

    // Never returns "0" or empty string for missing metrics
    expect(extractedNull.display).not.toBe("0");
    expect(extractedNull.display).not.toBe("");
  });

  it("calculates multi-year revenue trajectory widths dynamically relative to max revenue", () => {
    const financialStatements = [
      { period: "FY24", revenue_from_operations: { value: 3000, unit: "Cr" } },
      { period: "FY23", revenue_from_operations: { value: 1500, unit: "Cr" } },
      { period: "FY22", revenue_from_operations: { value: 750, unit: "Cr" } },
    ];

    const revs = financialStatements.map((fy) => Number(fy.revenue_from_operations.value));
    const maxRev = Math.max(...revs);
    expect(maxRev).toBe(3000);

    const widths = revs.map((r) => Math.round((r / maxRev) * 100));
    expect(widths).toEqual([100, 50, 25]);
  });
});
