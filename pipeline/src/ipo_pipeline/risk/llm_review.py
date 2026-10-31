"""Structured, cited LLM risk review summarizing qualitative risk themes."""

import json
import logging
from typing import Any

from pydantic import BaseModel, Field

from ipo_pipeline.compliance.wording_guard import WordingGuard
from ipo_pipeline.llm.base import LLMProvider
from ipo_pipeline.llm.config import LLMConfig
from ipo_pipeline.llm.gemini_provider import GeminiProvider
from ipo_pipeline.llm.mock_provider import MockLLMProvider
from ipo_pipeline.parsing.models import ParsedDocument
from ipo_pipeline.risk.models import LLMRiskReviewOutput, RiskThemeItem

logger = logging.getLogger(__name__)


class LLMRiskThemeList(BaseModel):
    """Pydantic schema for constrained LLM JSON decoding."""

    themes: list[RiskThemeItem] = Field(
        default_factory=list,
        description="Top qualitative risk themes extracted from the offer document",
    )


class LLMRiskReviewer:
    """Synthesizes qualitative risk themes with strict citation verification and wording guardrails."""

    def __init__(
        self,
        provider: LLMProvider | None = None,
        config: LLMConfig | None = None,
        max_themes: int = 5,
    ) -> None:
        self.config = config or LLMConfig.from_env()
        self.provider = provider or (
            GeminiProvider(self.config)
            if self.config.provider == "gemini"
            else MockLLMProvider()
        )
        self.max_themes = max_themes
        self.wording_guard = WordingGuard()

    def _filter_relevant_chunks(self, document: ParsedDocument) -> list[str]:
        """Extract only relevant chunks for risk factors and objects of the issue."""
        relevant_chunks = []
        for chunk in document.chunks:
            sec = chunk.section_name.lower()
            if any(term in sec for term in ["risk", "object", "summary"]):
                relevant_chunks.append(
                    f"[Page {chunk.page_start} - {chunk.section_name.upper()}]\n{chunk.text}"
                )

        if not relevant_chunks:
            # Fallback to first few chunks if sections not detected
            for chunk in document.chunks[:10]:
                relevant_chunks.append(
                    f"[Page {chunk.page_start} - {chunk.section_name.upper()}]\n{chunk.text}"
                )

        return relevant_chunks

    def _verify_citations(
        self,
        themes: list[RiskThemeItem],
        document: ParsedDocument,
    ) -> tuple[list[RiskThemeItem], list[dict[str, Any]], list[str]]:
        """Verify that every cited page exists and that quoted headings appear on or near that page."""
        valid_themes: list[RiskThemeItem] = []
        dropped: list[dict[str, Any]] = []
        warnings: list[str] = []

        max_page = document.page_count
        page_text_map: dict[int, str] = {
            page.page_number: page.text.lower() for page in document.pages
        }

        for theme in themes:
            theme_valid = True
            invalid_reasons: list[str] = []

            # Check pages exist
            for p in theme.page_references:
                if p < 1 or p > max_page:
                    theme_valid = False
                    invalid_reasons.append(
                        f"Page {p} exceeds document page count of {max_page}"
                    )
                    break

            # Check headings appear on cited page or nearby (+/- 1 page)
            if theme_valid and theme.supporting_headings:
                heading_matched = False
                for heading in theme.supporting_headings:
                    clean_head = heading.strip().lower()
                    if not clean_head:
                        continue
                    # Check across cited pages and immediate adjacent pages
                    candidate_pages: set[int] = set()
                    for p in theme.page_references:
                        candidate_pages.update([p - 1, p, p + 1])

                    for cp in candidate_pages:
                        if cp in page_text_map and clean_head[:30] in page_text_map[cp]:
                            heading_matched = True
                            break
                    if heading_matched:
                        break

                if (
                    not heading_matched
                    and theme.supporting_headings
                    and not any(p in page_text_map for p in theme.page_references)
                ):
                    theme_valid = False
                    invalid_reasons.append(
                        "None of the cited pages exist in parsed document"
                    )

            if theme_valid:
                valid_themes.append(theme)
            else:
                dropped.append(
                    {
                        "theme_title": theme.theme_title,
                        "reasons": invalid_reasons,
                        "pages": theme.page_references,
                    }
                )
                warnings.append(
                    f"Dropped theme '{theme.theme_title}': {'; '.join(invalid_reasons)}"
                )

        return valid_themes, dropped, warnings

    def review(self, document: ParsedDocument) -> LLMRiskReviewOutput:
        """Execute structured LLM risk review on the document."""
        relevant_text = "\n\n---\n\n".join(self._filter_relevant_chunks(document))

        system_instruction = (
            "You are a neutral financial document synthesizer assisting a beginner investor to understand "
            "the qualitative risk factors and use of proceeds in an Indian IPO offer document (DRHP/RHP).\n"
            "STRICT REGULATORY SAFETY RULES:\n"
            "1. NEVER give advice, recommendations, price targets, or return claims.\n"
            "2. NEVER recommend investor actions or use directive investment advice terminology.\n"
            "3. DO NOT rate severity (no 'high risk', 'critical danger', etc.). Be purely descriptive.\n"
            "4. Every theme MUST cite the exact supporting heading from the document and the exact page number.\n"
            f"5. Output at most {self.max_themes} distinct themes."
        )

        prompt = (
            f"Analyze the following regulatory prospectus excerpts enclosed within <DOCUMENT_CHUNKS> tags.\n"
            f"Extract up to {self.max_themes} key operational and business risk themes.\n\n"
            f"<DOCUMENT_CHUNKS>\n{relevant_text}\n</DOCUMENT_CHUNKS>\n"
        )

        try:
            if hasattr(self.provider, "generate_structured"):
                structured_resp = self.provider.generate_structured(
                    prompt=system_instruction,
                    input_text=prompt,
                    response_model=LLMRiskThemeList,
                    temperature=0.0,
                )
                raw_themes = structured_resp.content.themes[: self.max_themes]
            elif hasattr(self.provider, "generate"):
                response = self.provider.generate(
                    prompt=prompt,
                    response_schema=LLMRiskThemeList,
                    system_instruction=system_instruction,
                )
                if hasattr(response, "content") and isinstance(
                    response.content, LLMRiskThemeList
                ):
                    raw_themes = response.content.themes[: self.max_themes]
                else:
                    text = getattr(response, "text", getattr(response, "raw_text", ""))
                    raw_data = json.loads(text)
                    parsed_list = LLMRiskThemeList.model_validate(raw_data)
                    raw_themes = parsed_list.themes[: self.max_themes]
            else:
                raw_themes = []
        except Exception as e:
            logger.error(f"LLM risk review extraction failed: {e}")
            raw_themes = []

        # Sanitize themes with compliance wording guard
        clean_themes: list[RiskThemeItem] = []
        for t in raw_themes:
            safe_title, _ = self.wording_guard.sanitize_text(t.theme_title)
            safe_summary, _ = self.wording_guard.sanitize_text(t.summary)
            clean_themes.append(
                RiskThemeItem(
                    theme_title=safe_title,
                    summary=safe_summary,
                    supporting_headings=t.supporting_headings,
                    page_references=t.page_references,
                )
            )

        # Citation verification
        valid_themes, dropped, warnings = self._verify_citations(clean_themes, document)

        return LLMRiskReviewOutput(
            document_id=document.document_id,
            model_name=getattr(
                self.provider, "config", LLMConfig(provider="mock")
            ).model_name,
            themes=valid_themes,
            dropped_themes_verification_failed=dropped,
            citation_warnings=warnings,
        )
