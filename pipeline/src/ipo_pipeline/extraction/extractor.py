"""Document extraction pipeline coordinating section chunking, LLM invocation, citation verification, and caching."""

import hashlib
import json
import logging
import time
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from ipo_pipeline.extraction.prompts import GROUP_PROMPTS, PROMPT_VERSION
from ipo_pipeline.extraction.schema import (
    SCHEMA_VERSION,
    CompanyBasics,
    ExtractionOutput,
    FinancialsSummary,
    IssueDetails,
    LitigationSummary,
    ObjectsOfIssue,
    PeersSummary,
    PromotersAndShareholders,
    RelatedPartyTransactionsSummary,
    RiskFactorsSummary,
    Sourced,
)
from ipo_pipeline.extraction.validator import validate_extracted_group
from ipo_pipeline.llm.base import LLMProvider
from ipo_pipeline.llm.config import LLMConfig
from ipo_pipeline.llm.errors import InvalidOutputError
from ipo_pipeline.llm.gemini_provider import GeminiProvider
from ipo_pipeline.llm.ledger import UsageLedger
from ipo_pipeline.llm.mock_provider import MockLLMProvider
from ipo_pipeline.parsing.models import Chunk, PageText, ParsedDocument

logger = logging.getLogger(__name__)

GROUP_SECTION_MAPPING: dict[str, list[str]] = {
    "company_basics": ["summary_of_issue", "business_overview"],
    "issue_details": ["summary_of_issue", "issue_structure", "capital_structure"],
    "promoters": ["promoters", "capital_structure"],
    "financials": ["financial_information", "summary_of_issue"],
    "objects_of_issue": ["objects_of_issue"],
    "risk_factors": ["risk_factors"],
    "litigation": ["outstanding_litigation"],
    "related_party_transactions": ["related_party_transactions"],
    "peers": ["basis_for_issue_price"],
}

GROUP_MODELS: dict[str, type[BaseModel]] = {
    "company_basics": CompanyBasics,
    "issue_details": IssueDetails,
    "promoters": PromotersAndShareholders,
    "financials": FinancialsSummary,
    "objects_of_issue": ObjectsOfIssue,
    "risk_factors": RiskFactorsSummary,
    "litigation": LitigationSummary,
    "related_party_transactions": RelatedPartyTransactionsSummary,
    "peers": PeersSummary,
}

GROUP_RELEVANCE_KEYWORDS: dict[str, list[str]] = {
    "company_basics": [
        "corporate identity number",
        "cin",
        "registered office",
        "corporate office",
        "history and certain corporate matters",
        "our business",
        "brief overview",
        "name of our company",
    ],
    "issue_details": [
        "initial public offer",
        "fresh issue",
        "offer for sale",
        "face value",
        "price band",
        "book built",
        "listing",
        "bse",
        "nse",
        "equity shares of face value",
        "lot size",
        "bid/issue",
    ],
    "financials": [
        "statement of profit and loss",
        "restated consolidated statement",
        "restated statement of profit",
        "statement of assets and liabilities",
        "restated statement of assets",
        "restated statement of cash",
        "summary of restated",
        "balance sheet",
        "revenue from operations",
        "profit after tax",
        "ebitda",
        "total income",
        "cash flows",
        "net worth",
        "diluted eps",
        "basic eps",
        "borrowings",
        "total assets",
    ],
    "promoters": [
        "our promoter",
        "promoters of our company",
        "shareholding pattern",
        "promoter and promoter group",
        "equity share capital held by",
    ],
    "objects_of_issue": [
        "objects of the offer",
        "objects of the issue",
        "requirement of funds",
        "general corporate purposes",
        "funding capital expenditure",
    ],
    "risk_factors": [
        "internal risk factors",
        "risks relating to",
        "material risk",
    ],
    "litigation": [
        "outstanding litigation",
        "material civil litigation",
        "criminal proceedings",
        "actions taken by regulatory authorities",
        "tax proceedings",
    ],
    "related_party_transactions": [
        "related party disclosures",
        "related party transactions",
        "note on related party",
    ],
    "peers": [
        "comparison with listed industry peers",
        "peer group",
        "basis for issue price",
        "accounting ratios",
        "p/e ratio",
    ],
}


class ExtractionPipeline:
    """Manages section-to-group extraction, prompt-level retries, citation verification, and result caching."""

    def __init__(
        self,
        provider: LLMProvider | None = None,
        ledger: UsageLedger | None = None,
        output_dir: Path = Path("data/extracted"),
        max_group_retries: int = 2,
        max_chunks_per_group: int = 15,
    ) -> None:
        self.output_dir = Path(output_dir)
        self.provider = provider or self._init_default_provider()
        self.ledger = ledger or UsageLedger(
            ledger_path=self.output_dir / "llm_usage_ledger.jsonl"
        )
        self.max_group_retries = max_group_retries
        self.max_chunks_per_group = max_chunks_per_group

    @staticmethod
    def _init_default_provider() -> LLMProvider:
        cfg = LLMConfig.from_env()
        if cfg.api_key:
            return GeminiProvider(cfg)
        return MockLLMProvider(model_name="mock-unconfigured")

    def compute_cache_key(self, doc_id: str, model_name: str) -> str:
        """Generate deterministic cache key based on document hash, schema version, prompt version, and model."""
        raw_key = f"{doc_id}:{SCHEMA_VERSION}:{PROMPT_VERSION}:{model_name}"
        return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()

    def get_cache_path(self, doc_id: str, cache_key: str) -> Path:
        """Return path to cached extraction file."""
        return self.output_dir / doc_id / f"extraction_{cache_key}.json"

    def assemble_group_context(
        self,
        chunks: list[Chunk],
        relevant_sections: list[str],
        group_name: str = "",
    ) -> str:
        """Combine chunks corresponding to relevant section names with clear [[PAGE N]] markers."""
        keywords = GROUP_RELEVANCE_KEYWORDS.get(group_name, [])

        def _score_chunk(c: Chunk) -> int:
            text_lower = c.text.lower()
            score = 0
            score += len(c.tables) * 10
            for kw in keywords:
                if kw in text_lower:
                    score += 15
            if "term  description" in text_lower or "term  definition" in text_lower:
                score -= 40
            if c.section_name in relevant_sections:
                score += 20
            return score

        section_matched = [c for c in chunks if c.section_name in relevant_sections]
        # Include high-scoring keyword chunks from anywhere in document to handle misclassified headings
        high_relevance = [
            c for c in chunks if _score_chunk(c) >= 30 and c not in section_matched
        ]

        candidates = section_matched + high_relevance
        if not candidates:
            candidates = chunks[:4]

        if len(candidates) > self.max_chunks_per_group:
            ranked = sorted(candidates, key=_score_chunk, reverse=True)
            selected = ranked[: self.max_chunks_per_group]
            matching_chunks = sorted(
                selected, key=lambda c: (c.page_start, c.chunk_index)
            )
        else:
            matching_chunks = sorted(
                candidates, key=lambda c: (c.page_start, c.chunk_index)
            )

        context_lines: list[str] = []
        seen_pages: set[int] = set()

        for chunk in matching_chunks:
            for p_num in range(chunk.page_start, chunk.page_end + 1):
                if p_num not in seen_pages:
                    seen_pages.add(p_num)
                    context_lines.append(f"[[PAGE {p_num}]]")
            context_lines.append(chunk.text)
            for tbl in chunk.tables:
                if tbl.headers:
                    context_lines.append(
                        f"Table on page {tbl.page_number}: {', '.join(tbl.headers)}"
                    )

        return "\n\n".join(context_lines)

    def verify_citations(
        self,
        obj: Any,
        pages: list[PageText],
        warnings: list[str],
    ) -> None:
        """Deterministic citation verification.

        For each numeric value with a reported page, check that digits appear on that page.
        If missing, downgrade status to 'ambiguous'.
        """
        page_text_map: dict[int, str] = {p.page_number: p.text for p in pages}

        def _traverse(node: Any) -> None:
            if isinstance(node, Sourced):
                if (
                    node.value is not None
                    and node.page is not None
                    and node.status == "found"
                ):
                    val = node.value
                    is_numeric = False
                    num_val: float | None = None
                    if isinstance(val, int | float):
                        is_numeric = True
                        num_val = float(val)
                    elif isinstance(val, str):
                        cleaned = val.replace(",", "").replace("%", "").strip()
                        try:
                            num_val = float(cleaned)
                            is_numeric = True
                        except ValueError:
                            is_numeric = False

                    if is_numeric and num_val is not None:
                        page_text = page_text_map.get(node.page, "")
                        normalized_page_text = page_text.replace(",", "")

                        candidates: list[str] = []
                        if num_val.is_integer():
                            candidates.append(str(int(num_val)))
                            candidates.append(f"{int(num_val)}.00")
                            candidates.append(f"{int(num_val)}.0")
                        else:
                            candidates.append(str(num_val))
                            candidates.append(f"{num_val:.2f}")

                        raw_digits = "".join(c for c in str(val) if c.isdigit())
                        if raw_digits and len(raw_digits) >= 2:
                            candidates.append(raw_digits)

                        found = any(c in normalized_page_text for c in candidates if c)
                        if not found:
                            node.status = "ambiguous"
                            msg = (
                                f"Citation verification: value '{val}' (checked: {candidates}) "
                                f"not found on cited page {node.page}."
                            )
                            node.note = (f"{node.note}; {msg}") if node.note else msg
                            warnings.append(msg)
            elif isinstance(node, BaseModel):
                for _, field_val in node:
                    _traverse(field_val)
            elif isinstance(node, list):
                for item in node:
                    _traverse(item)

        _traverse(obj)

    def extract_group(
        self,
        group_name: str,
        doc_id: str,
        chunks: list[Chunk],
        model_cls: type[BaseModel],
    ) -> tuple[BaseModel, str, str]:
        """Extract a single schema group with validation, intelligent fallback tracking, and review guardrails.

        Returns (content, status, model_used).
        """
        sections = GROUP_SECTION_MAPPING.get(group_name, [])
        context = self.assemble_group_context(chunks, sections, group_name=group_name)
        prompt = GROUP_PROMPTS.get(group_name, GROUP_PROMPTS["company_basics"])

        last_error = ""
        current_prompt = prompt
        model_used = getattr(self.provider, "model_name", "unknown")

        for _attempt in range(1, self.max_group_retries + 1):
            try:
                response = self.provider.generate_structured(
                    prompt=current_prompt,
                    input_text=context,
                    response_model=model_cls,
                )

                # Record exact model used
                model_used = response.model_name

                # Record in usage ledger
                self.ledger.record_call(
                    document_hash=doc_id,
                    schema_group=group_name,
                    model=model_used,
                    input_tokens=response.input_tokens,
                    output_tokens=response.output_tokens,
                    latency_seconds=response.latency_seconds,
                )

                # Perform schema and semantic validations
                validation_errors = validate_extracted_group(
                    response.content, group_name
                )
                if validation_errors:
                    err_msg = "; ".join(validation_errors)
                    # If this was from fallback model, reject fabricated values and mark for review
                    if getattr(response, "was_fallback", False):
                        logger.warning(
                            f"Fallback model '{model_used}' extraction for group '{group_name}' "
                            f"failed semantic validation: {err_msg}. Marking for review."
                        )
                        empty_instance = model_cls()
                        return empty_instance, "review_required", model_used

                    # Otherwise, feed validation errors back into prompt for retry
                    last_error = f"Output validation failed: {err_msg}"
                    current_prompt = (
                        f"{prompt}\n\nPREVIOUS ATTEMPT FAILED VALIDATION:\n{err_msg}\n"
                        "Ensure all fields match the schema exactly with no inferred types."
                    )
                    continue

                return response.content, "success", model_used

            except InvalidOutputError as ie:
                last_error = str(ie)
                current_prompt = (
                    f"{prompt}\n\nPREVIOUS ATTEMPT FAILED VALIDATION:\n{last_error}\n"
                    "Ensure all fields match the schema exactly with no inferred types."
                )
            except Exception as e:
                last_error = str(e)
                from ipo_pipeline.llm.errors import SpendLimitExceededError

                if isinstance(e, SpendLimitExceededError):
                    raise
                break

        # Group failed all retries; instantiate empty model and mark review_required / failed
        empty_instance = model_cls()
        status = (
            "review_required"
            if "validation" in last_error.lower()
            else f"failed: {last_error[:100]}"
        )
        return empty_instance, status, model_used

    def extract(
        self, parsed_doc: ParsedDocument, force: bool = False
    ) -> ExtractionOutput:
        """Run complete extraction across all 9 schema groups with citation verification, intelligent fallback tracking, and caching."""
        doc_id = parsed_doc.document_id
        model_name = getattr(self.provider, "model_name", "unknown")
        cache_key = self.compute_cache_key(doc_id, model_name)
        cache_file = self.get_cache_path(doc_id, cache_key)
        doc_out_dir = self.output_dir / doc_id
        primary_file = doc_out_dir / "extraction.json"

        # Check full cache
        if not force and cache_file.exists():
            try:
                with open(cache_file, encoding="utf-8") as f:
                    cached_data = json.load(f)
                cached_output = ExtractionOutput.model_validate(cached_data)
                # If all groups succeeded, return immediately as cached
                if all(
                    s in ("success", "cached")
                    for s in cached_output.group_status.values()
                ):
                    for k in cached_output.group_status:
                        cached_output.group_status[k] = "cached"
                    return cached_output
            except Exception:
                pass  # invalid cache; re-run extraction

        # Load partial results from existing extraction or cache if available (resumption)
        prior_output: ExtractionOutput | None = None
        if not force:
            for candidate in [cache_file, primary_file]:
                if candidate.exists():
                    try:
                        with open(candidate, encoding="utf-8") as f:
                            prior_output = ExtractionOutput.model_validate(json.load(f))
                        break
                    except Exception:
                        pass

        output = ExtractionOutput(document_id=doc_id)
        chunks = parsed_doc.chunks

        attr_map = {
            "company_basics": "company_basics",
            "issue_details": "issue_details",
            "promoters": "promoters_and_shareholders",
            "financials": "financials",
            "objects_of_issue": "objects_of_issue",
            "risk_factors": "risk_factors",
            "litigation": "litigation",
            "related_party_transactions": "related_party_transactions",
            "peers": "peers",
        }

        # Extract each group independently
        group_results: dict[str, Any] = {}
        for group_name, model_cls in GROUP_MODELS.items():
            field_name = attr_map[group_name]
            # Resume existing successful chunks without duplicate requests
            if prior_output is not None and prior_output.group_status.get(
                group_name
            ) in ("success", "cached"):
                content = getattr(prior_output, field_name)
                status = "success"
                model_used = prior_output.group_models.get(group_name, model_name)
            else:
                content, status, model_used = self.extract_group(
                    group_name, doc_id, chunks, model_cls
                )
                if type(self.provider).__name__ == "GeminiProvider":
                    time.sleep(
                        1.5
                    )  # Gentle spacing between API calls to avoid RPM limits

            group_results[group_name] = content
            output.group_status[group_name] = status
            output.group_models[group_name] = model_used

            if status == "review_required":
                output.review_required[group_name] = True
                output.verification_warnings.append(
                    f"Group '{group_name}' marked for human review (validation failure or fallback review guard)."
                )

        # Assign extracted groups to output
        output.company_basics = group_results["company_basics"]
        output.issue_details = group_results["issue_details"]
        output.promoters_and_shareholders = group_results["promoters"]
        output.financials = group_results["financials"]
        output.objects_of_issue = group_results["objects_of_issue"]
        output.risk_factors = group_results["risk_factors"]
        output.litigation = group_results["litigation"]
        output.related_party_transactions = group_results["related_party_transactions"]
        output.peers = group_results["peers"]

        # Run deterministic citation verification
        verification_warnings: list[str] = []
        self.verify_citations(output, parsed_doc.pages, verification_warnings)
        output.verification_warnings.extend(verification_warnings)

        # Save to cache and primary output file
        doc_out_dir.mkdir(parents=True, exist_ok=True)

        json_str = output.model_dump_json(indent=2)
        with open(cache_file, "w", encoding="utf-8") as f:
            f.write(json_str)

        with open(primary_file, "w", encoding="utf-8") as f:
            f.write(json_str)

        return output
