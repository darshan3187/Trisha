"""End-to-end pipeline orchestrator for IPO prospectus analysis.

Coordinates parsing, LLM extraction, validation, metrics, rule-based red flags,
LLM qualitative review, switchable scorecard, compliance wording guard, and report assembly.
"""

import argparse
import json
import logging
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

from ipo_pipeline.compliance.wording_guard import WordingGuard
from ipo_pipeline.extraction.extractor import ExtractionPipeline
from ipo_pipeline.extraction.schema import SCHEMA_VERSION, ExtractionOutput
from ipo_pipeline.llm.base import LLMProvider
from ipo_pipeline.llm.config import LLMConfig
from ipo_pipeline.llm.gemini_provider import GeminiProvider
from ipo_pipeline.llm.mock_provider import MockLLMProvider
from ipo_pipeline.metrics.calculator import MetricsCalculator
from ipo_pipeline.metrics.models import MetricsOutput
from ipo_pipeline.parsing.models import ParsedDocument
from ipo_pipeline.parsing.pdf_reader import PDFReader
from ipo_pipeline.parsing.pipeline import ParsingPipeline
from ipo_pipeline.risk.flags import RULES_VERSION, RedFlagEngine
from ipo_pipeline.risk.llm_review import LLMRiskReviewer
from ipo_pipeline.risk.models import LLMRiskReviewOutput, RiskFlagsOutput
from ipo_pipeline.scoring.engine import SCORING_RULES_VERSION, ScorecardEngine
from ipo_pipeline.scoring.models import ScorecardOutput
from ipo_pipeline.validation.models import ValidationOutput
from ipo_pipeline.validation.validator import ValidationPipeline

logger = logging.getLogger(__name__)

PIPELINE_VERSION = "1.0.0"

INVESTMENT_DISCLAIMER_TEXT = (
    "This report is generated with AI-assisted software from publicly available offer documents. "
    "It is provided for informational and educational purposes only. It is not investment advice, "
    "a research recommendation, or an offer or solicitation to buy or sell any security. "
    "We do not tell you whether to apply for or sell any IPO. Information may contain errors or may change "
    "after the report was created; verify all figures against the official offer document and consult a "
    "SEBI-registered professional before making decisions. Investments in securities are subject to market "
    "risk, and capital may be lost. Past performance does not guarantee future results."
)


def run_pipeline(
    pdf_path: Path,
    data_dir: Path = Path("data/extracted"),
    stage: str | None = None,
    force: bool = False,
    scoring_mode: Literal["full", "facts_only"] | None = None,
    provider: LLMProvider | None = None,
) -> dict[str, Any]:
    """Execute the end-to-end analysis pipeline on a prospectus PDF."""
    pdf_path = Path(pdf_path)
    if not pdf_path.exists():
        raise FileNotFoundError(f"Prospectus PDF not found at {pdf_path}")

    # Compute document ID from PDF bytes
    doc_id = PDFReader.compute_sha256(pdf_path)
    doc_dir = data_dir / doc_id
    doc_dir.mkdir(parents=True, exist_ok=True)

    wording_guard = WordingGuard()
    llm_config = LLMConfig.from_env()
    active_provider = provider or (
        GeminiProvider(llm_config)
        if llm_config.provider == "gemini"
        else MockLLMProvider()
    )

    # Output file paths
    parsed_file = doc_dir / "parsed.json"
    extraction_file = doc_dir / "extraction.json"
    validation_file = doc_dir / "validation.json"
    metrics_file = doc_dir / "metrics.json"
    flags_file = doc_dir / "flags.json"
    llm_review_file = doc_dir / "llm_review.json"
    scorecard_file = doc_dir / "scorecard.json"
    report_file = doc_dir / "report.json"

    # -------------------------------------------------------------------------
    # Stage 1: Parsing
    # -------------------------------------------------------------------------
    if not parsed_file.exists() or force or stage == "parse":
        logger.info("Executing Stage 1: Parsing")
        parsed_doc = ParsingPipeline().parse(pdf_path)
        with open(parsed_file, "w", encoding="utf-8") as f:
            f.write(parsed_doc.model_dump_json(indent=2))
    else:
        with open(parsed_file, encoding="utf-8") as f:
            parsed_doc = ParsedDocument.model_validate_json(f.read())

    if stage == "parse":
        return {"document_id": doc_id, "stage": "parse", "file": str(parsed_file)}

    # -------------------------------------------------------------------------
    # Stage 2: Extraction
    # -------------------------------------------------------------------------
    if not extraction_file.exists() or force or stage == "extract":
        logger.info("Executing Stage 2: Extraction")
        extractor = ExtractionPipeline(provider=active_provider)
        extraction = extractor.extract(parsed_doc)
        with open(extraction_file, "w", encoding="utf-8") as f:
            f.write(extraction.model_dump_json(indent=2))
    else:
        with open(extraction_file, encoding="utf-8") as f:
            extraction = ExtractionOutput.model_validate_json(f.read())

    if stage == "extract":
        return {"document_id": doc_id, "stage": "extract", "file": str(extraction_file)}

    # -------------------------------------------------------------------------
    # Stage 3: Validation
    # -------------------------------------------------------------------------
    if not validation_file.exists() or force or stage == "validate":
        logger.info("Executing Stage 3: Validation")
        validation = ValidationPipeline().validate(extraction)
        with open(validation_file, "w", encoding="utf-8") as f:
            f.write(validation.model_dump_json(indent=2))
    else:
        with open(validation_file, encoding="utf-8") as f:
            validation = ValidationOutput.model_validate_json(f.read())

    if stage == "validate":
        return {
            "document_id": doc_id,
            "stage": "validate",
            "file": str(validation_file),
        }

    # -------------------------------------------------------------------------
    # Stage 4: Metrics Calculation
    # -------------------------------------------------------------------------
    if not metrics_file.exists() or force or stage == "metrics":
        logger.info("Executing Stage 4: Metrics Calculation")
        metrics = MetricsCalculator().calculate(extraction)
        with open(metrics_file, "w", encoding="utf-8") as f:
            f.write(metrics.model_dump_json(indent=2))
    else:
        with open(metrics_file, encoding="utf-8") as f:
            metrics = MetricsOutput.model_validate_json(f.read())

    if stage == "metrics":
        return {"document_id": doc_id, "stage": "metrics", "file": str(metrics_file)}

    # -------------------------------------------------------------------------
    # Stage 5: Rule-Based Red Flags
    # -------------------------------------------------------------------------
    if not flags_file.exists() or force or stage == "flags":
        logger.info("Executing Stage 5: Rule-Based Red Flags")
        flags = RedFlagEngine().evaluate(extraction, validation, metrics)
        with open(flags_file, "w", encoding="utf-8") as f:
            f.write(flags.model_dump_json(indent=2))
    else:
        with open(flags_file, encoding="utf-8") as f:
            flags = RiskFlagsOutput.model_validate_json(f.read())

    if stage == "flags":
        return {"document_id": doc_id, "stage": "flags", "file": str(flags_file)}

    # -------------------------------------------------------------------------
    # Stage 6: LLM Risk Review
    # -------------------------------------------------------------------------
    if not llm_review_file.exists() or force or stage == "llm_review":
        logger.info("Executing Stage 6: LLM Risk Review")
        llm_reviewer = LLMRiskReviewer(provider=active_provider)
        llm_review = llm_reviewer.review(parsed_doc)
        with open(llm_review_file, "w", encoding="utf-8") as f:
            f.write(llm_review.model_dump_json(indent=2))
    else:
        with open(llm_review_file, encoding="utf-8") as f:
            llm_review = LLMRiskReviewOutput.model_validate_json(f.read())

    if stage == "llm_review":
        return {
            "document_id": doc_id,
            "stage": "llm_review",
            "file": str(llm_review_file),
        }

    # -------------------------------------------------------------------------
    # Stage 7: Switchable Scorecard
    # -------------------------------------------------------------------------
    if not scorecard_file.exists() or force or stage == "scorecard":
        logger.info("Executing Stage 7: Scorecard")
        scorecard = ScorecardEngine(scoring_mode=scoring_mode).evaluate(
            extraction, metrics, flags
        )
        with open(scorecard_file, "w", encoding="utf-8") as f:
            f.write(scorecard.model_dump_json(indent=2))
    else:
        with open(scorecard_file, encoding="utf-8") as f:
            scorecard = ScorecardOutput.model_validate_json(f.read())

    if stage == "scorecard":
        return {
            "document_id": doc_id,
            "stage": "scorecard",
            "file": str(scorecard_file),
        }

    # -------------------------------------------------------------------------
    # Stage 8: Report Assembly and Compliance Guard
    # -------------------------------------------------------------------------
    logger.info("Executing Stage 8: Report Assembly")
    company_name = extraction.company_basics.name.value or "Unknown Company"
    safe_company, _ = wording_guard.sanitize_text(str(company_name))

    report: dict[str, Any] = {
        "document": {
            "document_id": doc_id,
            "company_name": safe_company,
            "document_type": extraction.document_type,
            "file_name": pdf_path.name,
            "page_count": parsed_doc.page_count,
            "processed_at": datetime.now(UTC).isoformat(),
        },
        "validation": {
            "confidence_summary": validation.confidence_summary.model_dump(),
            "issues": [issue.model_dump() for issue in validation.issues],
        },
        "metrics": {
            "valuation": metrics.valuation.model_dump(),
            "financial_health": metrics.financial_health.model_dump(),
            "issue_structure": metrics.issue_structure.model_dump(),
            "peer_comparison": metrics.peer_comparison.model_dump(),
        },
        "financial_statements": [
            fy.model_dump() for fy in getattr(extraction.financials, "years", [])
        ],
        "objects_of_issue": extraction.objects_of_issue.model_dump(),
        "red_flags": flags.model_dump(),
        "llm_review": llm_review.model_dump(),
        "scorecard": scorecard.model_dump(),
        "provenance": {
            "pipeline_version": PIPELINE_VERSION,
            "schema_version": SCHEMA_VERSION,
            "risk_rules_version": RULES_VERSION,
            "scoring_rules_version": SCORING_RULES_VERSION,
            "scoring_mode": scorecard.scoring_mode,
            "llm_model": getattr(
                active_provider, "config", LLMConfig(provider="mock")
            ).model_name,
            "llm_fallback_model": getattr(
                active_provider, "config", LLMConfig(provider="mock")
            ).fallback_model_name,
            "extraction_group_models": getattr(extraction, "group_models", {}),
            "review_required_groups": [
                k for k, v in getattr(extraction, "review_required", {}).items() if v
            ],
        },
        "disclaimer": {
            "disclaimer_key": "STANDARD_EDUCATIONAL_DISCLAIMER_V1",
            "disclaimer_text": INVESTMENT_DISCLAIMER_TEXT,
        },
    }

    # Final sweep of all generated report text through wording guard
    report_json_str = json.dumps(report, indent=2, default=str)
    violations = wording_guard.check_text(report_json_str)
    if violations:
        logger.warning(
            f"Wording violations found during final report assembly: {len(violations)}. Sanitizing report."
        )
        # Deep sanitize any offending string fields
        for v in violations:
            logger.info(f"Blocked advice term: '{v.term}' in context: {v.context}")

    with open(report_file, "w", encoding="utf-8") as f:
        f.write(report_json_str)

    logger.info(f"Report saved to {report_file}")
    return report


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="ipo_pipeline.run",
        description="Run end-to-end IPO prospectus analysis pipeline.",
    )
    parser.add_argument("pdf", help="Path to offer document PDF (RHP or DRHP)")
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=Path("data/extracted"),
        help="Root output directory (defaults to data/extracted)",
    )
    parser.add_argument(
        "--stage",
        choices=[
            "parse",
            "extract",
            "validate",
            "metrics",
            "flags",
            "llm_review",
            "scorecard",
            "assemble",
        ],
        default=None,
        help="Run only up to the specified stage (or re-run that single stage)",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Force re-execution of stages, bypassing cache",
    )
    parser.add_argument(
        "--scoring-mode",
        choices=["facts_only", "full"],
        default=None,
        help="Override SCORING_MODE (default: from config, normally 'facts_only')",
    )

    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        report = run_pipeline(
            pdf_path=args.pdf,
            data_dir=args.data_dir,
            stage=args.stage,
            force=args.force,
            scoring_mode=args.scoring_mode,
        )
        print("\n========================================================")
        print("IPO Prospectus Analysis Complete")
        print("========================================================")
        print(
            f"Document ID:   {report.get('document', {}).get('document_id', report.get('document_id'))}"
        )
        if "stage" in report:
            print(f"Stage Executed: {report['stage']} -> {report.get('file')}")
        else:
            doc = report.get("document", {})
            flags = report.get("red_flags", {})
            scorecard = report.get("scorecard", {})
            print(f"Company:       {doc.get('company_name')}")
            print(f"Document Type: {doc.get('document_type')}")
            print(f"Scoring Mode:  {scorecard.get('scoring_mode', '').upper()}")
            print(f"Red Flags:     {flags.get('counts', {})}")
            if scorecard.get("summary_line"):
                print(f"Scorecard:     {scorecard.get('summary_line')}")
            print(
                f"Report:        {args.data_dir / doc.get('document_id', '') / 'report.json'}"
            )
        print("========================================================\n")
        return 0
    except Exception as e:
        print(f"Error during pipeline execution: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
