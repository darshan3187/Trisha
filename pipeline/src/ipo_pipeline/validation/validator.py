"""Validation pipeline orchestrating deterministic checks and confidence scoring."""

from pathlib import Path

from ipo_pipeline.extraction.schema import ExtractionOutput
from ipo_pipeline.validation.checks import (
    check_v01_required_fields,
    check_v02_balance_check,
    check_v03_consistent_units,
    check_v04_chronological_years,
    check_v05_issue_size_sum,
    check_v06_objects_of_issue_sum,
    check_v07_percentage_plausibility,
    check_v08_price_band_rhp,
    check_v09_citation_ambiguity_carried_forward,
    check_v10_yoy_jumps,
)
from ipo_pipeline.validation.config import ValidationConfig
from ipo_pipeline.validation.models import (
    ConfidenceSummary,
    ValidationIssue,
    ValidationOutput,
)


class ValidationPipeline:
    """Runs deterministic data integrity and accounting checks on extracted IPO figures."""

    def __init__(self, config: ValidationConfig | None = None) -> None:
        self.config = config or ValidationConfig()

    def validate(self, extraction: ExtractionOutput) -> ValidationOutput:
        """Execute checks V-01 through V-10 and compile structured confidence output."""
        issues: list[ValidationIssue] = []

        # Run checks in canonical sequence
        check_v01_required_fields(extraction, issues)
        check_v02_balance_check(extraction, self.config, issues)
        check_v03_consistent_units(extraction, issues)
        check_v04_chronological_years(extraction, issues)
        check_v05_issue_size_sum(extraction, self.config, issues)
        check_v06_objects_of_issue_sum(extraction, self.config, issues)
        check_v07_percentage_plausibility(extraction, self.config, issues)
        check_v08_price_band_rhp(extraction, issues)
        check_v09_citation_ambiguity_carried_forward(extraction, issues)
        check_v10_yoy_jumps(extraction, self.config, issues)

        error_cnt = sum(1 for i in issues if i.severity == "error")
        warning_cnt = sum(1 for i in issues if i.severity == "warning")
        info_cnt = sum(1 for i in issues if i.severity == "info")

        summary = ConfidenceSummary(
            error_count=error_cnt,
            warning_count=warning_cnt,
            info_count=info_cnt,
        )

        return ValidationOutput(
            document_id=extraction.document_id,
            schema_version=extraction.schema_version,
            is_valid=(error_cnt == 0),
            issues=issues,
            confidence_summary=summary,
        )

    def save(self, output: ValidationOutput, output_dir: Path) -> Path:
        """Persist validation output to data/extracted/<doc_id>/validation.json."""
        target_dir = output_dir / output.document_id
        target_dir.mkdir(parents=True, exist_ok=True)
        file_path = target_dir / "validation.json"
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(output.model_dump_json(indent=2))
        return file_path
