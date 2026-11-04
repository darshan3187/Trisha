import { describe, it, expect } from "vitest";
import { mockReportFactsOnly, mockReportFull } from "@/lib/mockData";

describe("Report Scoring Mode Contracts", () => {
  it("in facts_only mode, score factor bands and summary line are null", () => {
    const data = mockReportFactsOnly.data as Record<string, unknown>;
    const scorecard = data.scorecard as {
      scoring_mode: string;
      factors: unknown;
      summary_line: unknown;
      facts_summary: { total_metrics_evaluated: number };
    };
    expect(scorecard.scoring_mode).toBe("facts_only");
    expect(scorecard.factors).toBeNull();
    expect(scorecard.summary_line).toBeNull();
    expect(scorecard.facts_summary.total_metrics_evaluated).toBeGreaterThan(0);
  });

  it("in full mode, displays 5 neutral concern bands without an overall verdict number", () => {
    const data = mockReportFull.data as Record<string, unknown>;
    const scorecard = data.scorecard as {
      scoring_mode: string;
      factors: unknown[];
      summary_line: string;
      overall_score?: number;
      rating?: string;
    };
    expect(scorecard.scoring_mode).toBe("full");
    expect(scorecard.factors).toHaveLength(5);
    expect(scorecard.summary_line).toContain("5 of 5 factors evaluated");
    // Ensure no verdict score or overall rating number
    expect(scorecard.overall_score).toBeUndefined();
    expect(scorecard.rating).toBeUndefined();
  });
});
