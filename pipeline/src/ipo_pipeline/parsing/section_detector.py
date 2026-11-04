"""Section boundary detection utilizing document outline and heading pattern matching."""

import re
from typing import NamedTuple

from ipo_pipeline.parsing.models import PageText, ParseWarning, Section


class SectionRule(NamedTuple):
    name: str
    patterns: list[re.Pattern[str]]
    canonical_title: str


# Canonical DRHP/RHP sections and pattern rules (compiled with IGNORECASE)
DEFAULT_SECTION_RULES: list[SectionRule] = [
    SectionRule(
        name="summary_of_issue",
        patterns=[
            re.compile(
                r"^\s*(?:SECTION\s+[IVXLCDM]+\s*[-–:]\s*)?SUMMARY\s+OF\s+(?:THE\s+)?(?:OFFER\s+DOCUMENT|ISSUE|OFFER)",
                re.I | re.M,
            ),
            re.compile(r"^\s*(?:ISSUE|OFFER)\s+SUMMARY", re.I | re.M),
        ],
        canonical_title="Summary of the Offer Document / Issue",
    ),
    SectionRule(
        name="risk_factors",
        patterns=[
            re.compile(
                r"^\s*(?:SECTION\s+[IVXLCDM]+\s*[-–:]\s*)?RISK\s+FACTORS", re.I | re.M
            ),
            re.compile(r"^\s*INTERNAL\s+RISK\s+FACTORS", re.I | re.M),
        ],
        canonical_title="Risk Factors",
    ),
    SectionRule(
        name="capital_structure",
        patterns=[
            re.compile(
                r"^\s*(?:SECTION\s+[IVXLCDM]+\s*[-–:]\s*)?CAPITAL\s+STRUCTURE",
                re.I | re.M,
            ),
        ],
        canonical_title="Capital Structure",
    ),
    SectionRule(
        name="objects_of_issue",
        patterns=[
            re.compile(
                r"^\s*(?:SECTION\s+[IVXLCDM]+\s*[-–:]\s*)?OBJECTS\s+OF\s+(?:THE\s+)?(?:ISSUE|OFFER)",
                re.I | re.M,
            ),
            re.compile(r"^\s*REQUIREMENT\s+OF\s+FUNDS", re.I | re.M),
        ],
        canonical_title="Objects of the Issue",
    ),
    SectionRule(
        name="basis_for_issue_price",
        patterns=[
            re.compile(
                r"^\s*(?:SECTION\s+[IVXLCDM]+\s*[-–:]\s*)?BASIS\s+FOR\s+(?:THE\s+)?(?:ISSUE|OFFER)\s+PRICE",
                re.I | re.M,
            ),
        ],
        canonical_title="Basis for Issue Price",
    ),
    SectionRule(
        name="business_overview",
        patterns=[
            re.compile(
                r"^\s*(?:SECTION\s+[IVXLCDM]+\s*[-–:]\s*)?OUR\s+BUSINESS", re.I | re.M
            ),
            re.compile(
                r"^\s*(?:SECTION\s+[IVXLCDM]+\s*[-–:]\s*)?BUSINESS\s+OVERVIEW",
                re.I | re.M,
            ),
            re.compile(
                r"^\s*(?:SECTION\s+[IVXLCDM]+\s*[-–:]\s*)?INDUSTRY\s+OVERVIEW",
                re.I | re.M,
            ),
        ],
        canonical_title="Our Business / Industry Overview",
    ),
    SectionRule(
        name="financial_information",
        patterns=[
            re.compile(
                r"^\s*(?:SECTION\s+[IVXLCDM]+\s*[-–:—\ufffd\x96~]?\s*)?FINANCIAL\s+INFORMATION",
                re.I | re.M,
            ),
            re.compile(
                r"^\s*(?:SECTION\s+[IVXLCDM]+\s*[-–:—\ufffd\x96~]?\s*)?FINANCIAL\s+STATEMENTS",
                re.I | re.M,
            ),
            re.compile(
                r"^\s*(?:SUMMARY\s+OF\s+)?RESTATED\s+(?:FINANCIAL\s+)?(?:STATEMENTS?|INFORMATION)",
                re.I | re.M,
            ),
            re.compile(
                r"^\s*(?:SUMMARY\s+OF\s+)?RESTATED\s+STATEMENT\s+OF",
                re.I | re.M,
            ),
        ],
        canonical_title="Financial Information",
    ),
    SectionRule(
        name="related_party_transactions",
        patterns=[
            re.compile(
                r"^\s*(?:SECTION\s+[IVXLCDM]+\s*[-–:]\s*)?RELATED\s+PARTY\s+TRANSACTIONS",
                re.I | re.M,
            ),
        ],
        canonical_title="Related Party Transactions",
    ),
    SectionRule(
        name="outstanding_litigation",
        patterns=[
            re.compile(
                r"^\s*(?:SECTION\s+[IVXLCDM]+\s*[-–:]\s*)?OUTSTANDING\s+LITIGATION\s+AND\s+MATERIAL\s+DEVELOPMENTS",
                re.I | re.M,
            ),
            re.compile(
                r"^\s*(?:SECTION\s+[IVXLCDM]+\s*[-–:]\s*)?LEGAL\s+AND\s+OTHER\s+INFORMATION",
                re.I | re.M,
            ),
        ],
        canonical_title="Outstanding Litigation and Material Developments",
    ),
    SectionRule(
        name="promoters",
        patterns=[
            re.compile(
                r"^\s*(?:SECTION\s+[IVXLCDM]+\s*[-–:]\s*)?OUR\s+PROMOTERS\s+AND\s+(?:PROMOTER\s+GROUP|MANAGEMENT)",
                re.I | re.M,
            ),
            re.compile(
                r"^\s*(?:SECTION\s+[IVXLCDM]+\s*[-–:]\s*)?PROMOTERS\s+AND\s+MANAGEMENT",
                re.I | re.M,
            ),
        ],
        canonical_title="Our Promoters and Promoter Group",
    ),
    SectionRule(
        name="issue_structure",
        patterns=[
            re.compile(
                r"^\s*(?:SECTION\s+[IVXLCDM]+\s*[-–:]\s*)?(?:ISSUE|OFFER)\s+STRUCTURE",
                re.I | re.M,
            ),
            re.compile(
                r"^\s*(?:SECTION\s+[IVXLCDM]+\s*[-–:]\s*)?TERMS\s+OF\s+(?:THE\s+)?(?:ISSUE|OFFER)",
                re.I | re.M,
            ),
        ],
        canonical_title="Issue Structure / Terms of the Issue",
    ),
]


class SectionDetector:
    """Detects section boundaries using Table of Contents metadata and heading regex scanning."""

    def __init__(self, rules: list[SectionRule] | None = None) -> None:
        self.rules = rules or DEFAULT_SECTION_RULES

    def detect_sections(
        self,
        pages: list[PageText],
        toc: list[list[int | str]] | None = None,
    ) -> tuple[list[Section], list[ParseWarning]]:
        """Identify start and end pages for all canonical sections."""
        warnings: list[ParseWarning] = []
        if not pages:
            return [], [
                ParseWarning(
                    code="NO_PAGES", message="Document has no pages to analyze"
                )
            ]

        total_pages = len(pages)
        detected_starts: dict[
            str, tuple[int, str, str, str]
        ] = {}  # name -> (page, title, method, confidence)

        # 1. Try TOC / bookmarks if available
        if toc:
            for item in toc:
                if len(item) >= 3:
                    _, title_str, page_val = item[0], str(item[1]), item[2]
                    try:
                        p_num = int(page_val)
                    except (ValueError, TypeError):
                        continue

                    if not (1 <= p_num <= total_pages):
                        continue

                    for rule in self.rules:
                        if rule.name not in detected_starts:
                            for pat in rule.patterns:
                                if pat.search(title_str.strip()):
                                    detected_starts[rule.name] = (
                                        p_num,
                                        title_str.strip(),
                                        "toc",
                                        "high",
                                    )
                                    break

        # 2. Text heading scan for missing sections
        for page in pages:
            if not page.has_extractable_text:
                continue

            # Check the first 800 characters of the page for prominent section titles
            sample_header = page.text[:800]
            for rule in self.rules:
                if rule.name in detected_starts:
                    continue

                for pat in rule.patterns:
                    match = pat.search(sample_header)
                    if match:
                        detected_starts[rule.name] = (
                            page.page_number,
                            match.group(0).strip(),
                            "regex",
                            "medium",
                        )
                        break

        # 2.5 Assign opening pages before the first section to summary_of_issue
        if detected_starts:
            earliest_page = min(val[0] for val in detected_starts.values())
            if earliest_page > 1 and "summary_of_issue" not in detected_starts:
                detected_starts["summary_of_issue"] = (
                    1,
                    "Front Cover / Summary of the Offer Document",
                    "preliminary_cover",
                    "high",
                )

        # 3. Report missing sections explicitly
        found_names = set(detected_starts.keys())
        for rule in self.rules:
            if rule.name not in found_names:
                warnings.append(
                    ParseWarning(
                        code="SECTION_NOT_FOUND",
                        message=f"Canonical section '{rule.canonical_title}' ({rule.name}) was not detected",
                        severity="warning",
                    )
                )

        if not detected_starts:
            warnings.append(
                ParseWarning(
                    code="NO_SECTIONS_DETECTED",
                    message="No canonical section boundaries could be identified",
                    severity="error",
                )
            )
            # Create a single fallback section covering entire document
            fallback_section = Section(
                name="full_document",
                title="Full Document (Unpartitioned)",
                start_page=1,
                end_page=total_pages,
                detection_method="provisional_fallback",
                confidence="low",
                warnings=[
                    "Entire document used as fallback section because no headers matched"
                ],
            )
            return [fallback_section], warnings

        # 4. Sort detected sections by start_page and calculate end_page boundaries
        sorted_sections = sorted(detected_starts.items(), key=lambda item: item[1][0])
        sections: list[Section] = []

        for i, (name, (start_p, title, method, conf)) in enumerate(sorted_sections):
            if i + 1 < len(sorted_sections):
                next_start = sorted_sections[i + 1][1][0]
                end_p = max(start_p, next_start - 1)
            else:
                end_p = total_pages

            sec_warnings: list[str] = []
            if end_p < start_p:
                end_p = start_p
                sec_warnings.append("Adjusted overlapping section boundary")

            sections.append(
                Section(
                    name=name,
                    title=title,
                    start_page=start_p,
                    end_page=end_p,
                    detection_method=method,
                    confidence=conf,
                    warnings=sec_warnings,
                )
            )

        return sections, warnings
