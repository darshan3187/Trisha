"""Tests for compliance wording guard and regulatory advice protection."""

from pathlib import Path

import pytest

from ipo_pipeline.compliance.wording_guard import DEFAULT_PLACEHOLDER, WordingGuard


@pytest.fixture
def guard() -> WordingGuard:
    return WordingGuard()


# --- Blocked Terms Tests ---
def test_blocked_advice_words(guard: WordingGuard) -> None:
    samples = [
        "Investors should buy this stock for listing gains.",
        "We recommend investors sell after day one.",
        "You should apply for retail category allotment.",
        "Retail investors should avoid this high-debt issue.",
        "Investors can subscribe for long term growth.",
        "This company is a guaranteed multibagger.",
    ]
    for s in samples:
        violations = guard.check_text(s)
        assert len(violations) > 0, f"Expected violation in: '{s}'"
        sanitized, _ = guard.sanitize_text(s)
        assert sanitized == DEFAULT_PLACEHOLDER


def test_blocked_advisory_phrases(guard: WordingGuard) -> None:
    phrases = [
        "This is the best IPO of the current quarter.",
        "Broker top pick for defensive investors.",
        "Our target price is 450 INR per share.",
        "You must invest in this offering.",
        "It is a sure-shot listing gain candidate.",
    ]
    for p in phrases:
        violations = guard.check_text(p)
        assert len(violations) > 0, f"Expected phrase violation in: '{p}'"


# --- Allowed Neutral Words / False-Positive Tests ---
def test_allowed_neutral_prospectus_language(guard: WordingGuard) -> None:
    neutral_samples = [
        "Total issue proceeds will be used for general corporate purposes where applicable.",
        "The selling shareholders are participating through an offer for sale.",
        "Post-issue promoter holding is 55.4% of total paid-up share capital.",
        "The company has entered into master supply contracts with its key supplier.",
        "Payment is not applicable under section 5 of the arrangement.",
        "The pre-issue holding is held across founding family members.",
    ]
    for s in neutral_samples:
        violations = guard.check_text(s)
        assert (
            len(violations) == 0
        ), f"False positive detected in neutral sentence: '{s}', got violations: {violations}"
        sanitized, _ = guard.sanitize_text(s)
        assert sanitized == s


# --- File and Directory Scanning Tests ---
def test_scan_text_file(tmp_path: Path, guard: WordingGuard) -> None:
    clean_file = tmp_path / "clean.txt"
    clean_file.write_text(
        "Revenue from operations is 500 Crore INR. Net profit margin is 12%.",
        encoding="utf-8",
    )
    assert guard.scan_file(clean_file) == []

    dirty_file = tmp_path / "dirty.txt"
    dirty_file.write_text(
        "Investors must buy this IPO at cut-off price.", encoding="utf-8"
    )
    violations = guard.scan_file(dirty_file)
    assert len(violations) > 0
    assert any("buy" in v.term.lower() for _, v in violations)
