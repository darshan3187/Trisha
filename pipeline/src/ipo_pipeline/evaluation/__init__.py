"""Evaluation harness package for comparing extraction outputs against human ground truth."""

from ipo_pipeline.evaluation.comparator import (
    ComparisonResult,
    DocumentEvalReport,
    EvaluationReport,
    evaluate_document,
)

__all__ = [
    "ComparisonResult",
    "DocumentEvalReport",
    "EvaluationReport",
    "evaluate_document",
]
