import { describe, it, expect } from "vitest";
import { STRINGS } from "@/lib/strings";

const FORBIDDEN_WORDS = [
  "buy",
  "sell",
  "apply",
  "avoid",
  "subscribe",
  "multibagger",
  "guaranteed",
  "best ipo",
  "top pick",
  "target price",
];

// Whitelist patterns for legitimate financial or statutory phrases
const WHITELIST_REGEXES = [
  /not applicable/i,
  /selling shareholders/i,
  /offer for sale/i,
  /(?:do\s+not|never)\s+advise\s+on\s+whether\s+to\s+.*?or\s+sell\b/i,
  /(?:offer\s+or\s+)?solicitation\s+to\s+buy\s+or\s+sell/i,
  /screened against advisory terms \(e\.g\. buy, sell\)/i,
];

function checkTextForViolations(text: string): string[] {
  let cleanText = text;
  for (const regex of WHITELIST_REGEXES) {
    cleanText = cleanText.replace(regex, "___WHITELISTED___");
  }

  const found: string[] = [];
  const lower = cleanText.toLowerCase();

  for (const word of FORBIDDEN_WORDS) {
    const boundaryRegex = new RegExp(`\\b${word}\\b`, "i");
    if (boundaryRegex.test(lower)) {
      found.push(word);
    }
  }
  return found;
}

function extractAllStrings(obj: Record<string, unknown>): string[] {
  let strings: string[] = [];
  for (const key of Object.keys(obj)) {
    const val = obj[key];
    if (typeof val === "string") {
      strings.push(val);
    } else if (typeof val === "object" && val !== null) {
      strings = strings.concat(extractAllStrings(val as Record<string, unknown>));
    }
  }
  return strings;
}

describe("Central STRINGS Module Compliance Guard", () => {
  it("contains zero un-whitelisted forbidden recommendation words across all categories", () => {
    const allStrings = extractAllStrings(STRINGS);
    expect(allStrings.length).toBeGreaterThan(20);

    const violations: { text: string; word: string }[] = [];

    for (const str of allStrings) {
      const words = checkTextForViolations(str);
      for (const w of words) {
        violations.push({ text: str, word: w });
      }
    }

    expect(violations).toEqual([]);
  });
});
