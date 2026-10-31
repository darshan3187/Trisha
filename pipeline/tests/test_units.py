"""Tests for deterministic unit normalization and exact currency conversions."""

from decimal import Decimal

import pytest

from ipo_pipeline.units import (
    CanonicalUnit,
    IncompatibleUnitError,
    MissingUnitError,
    UnrecognizedUnitError,
    convert_between_units,
    detect_mixed_units,
    normalize_to_canonical,
)


def test_unit_conversion_lakh_crore_million() -> None:
    """Exact conversion multipliers: 1 Crore = 10 Million = 100 Lakh = 10,000,000 INR."""
    # 1. Lakh conversion: 50.5 Lakh = 50.5 * 100,000 = 5,050,000 INR
    res_lakh = normalize_to_canonical(Decimal("50.5"), "INR Lakh")
    assert res_lakh is not None
    assert res_lakh.canonical_value == Decimal("5050000.0")
    assert res_lakh.canonical_unit == CanonicalUnit.INR

    # 2. Crore conversion: 25.0 Crore = 25 * 10,000,000 = 250,000,000 INR
    res_cr = normalize_to_canonical(Decimal("25.0"), "INR Crore")
    assert res_cr is not None
    assert res_cr.canonical_value == Decimal("250000000.0")
    assert res_cr.canonical_unit == CanonicalUnit.INR

    # 3. Million conversion: 10.0 Million = 10 * 1,000,000 = 10,000,000 INR = 1.0 Crore
    res_mn = normalize_to_canonical(Decimal("10.0"), "INR Million")
    assert res_mn is not None
    assert res_mn.canonical_value == Decimal("10000000.0")
    assert res_mn.canonical_unit == CanonicalUnit.INR

    # 4. Thousand conversion: 120 Thousand = 120,000 INR
    res_th = normalize_to_canonical(Decimal("120"), "INR Thousand")
    assert res_th is not None
    assert res_th.canonical_value == Decimal("120000")


def test_convert_between_units() -> None:
    """Direct conversion between denominations within the same category."""
    # 1 Crore = 100 Lakhs
    val_lakh = convert_between_units(Decimal("1.5"), "INR Crore", "INR Lakh")
    assert val_lakh == Decimal("150.0")

    # 20 Million = 2.0 Crores
    val_cr = convert_between_units(Decimal("20"), "INR Million", "INR Crore")
    assert val_cr == Decimal("2.0")

    # 5,000,000 Shares = 50.0 Lakh Shares
    val_shares = convert_between_units(Decimal("5000000"), "shares", "lakh shares")
    assert val_shares == Decimal("50.0")


def test_mixed_units_detection() -> None:
    """Detect when multiple differing currency denominations appear together."""
    # Consistent units: only INR Crore
    assert detect_mixed_units(["INR Crore", "crores", "INR Crore"]) == []

    # Mixed units: INR Million and INR Crore
    mixed = detect_mixed_units(["INR Million", "INR Crore", "INR Million"])
    assert mixed == ["inr crore", "inr million"]

    # Empty list
    assert detect_mixed_units([]) == []


def test_unrecognized_unit_refusal() -> None:
    """Refuse to convert unknown or foreign units; raise UnrecognizedUnitError."""
    with pytest.raises(UnrecognizedUnitError):
        normalize_to_canonical(Decimal("100"), "USD")

    with pytest.raises(UnrecognizedUnitError):
        normalize_to_canonical(Decimal("50"), "Bitcoin")


def test_missing_unit_refusal() -> None:
    """Refuse to convert when unit is missing or empty."""
    with pytest.raises(MissingUnitError):
        normalize_to_canonical(Decimal("100"), None)

    with pytest.raises(MissingUnitError):
        normalize_to_canonical(Decimal("100"), "   ")


def test_incompatible_unit_category_refusal() -> None:
    """Refuse cross-category conversions (e.g. currency to share count)."""
    with pytest.raises(IncompatibleUnitError):
        convert_between_units(Decimal("100"), "INR Crore", "shares")


@pytest.mark.parametrize(
    ("amount", "unit", "target_unit"),
    [
        (Decimal("1.0"), "INR Crore", "INR Lakh"),
        (Decimal("10.0"), "INR Million", "INR Crore"),
        (Decimal("250000.0"), "INR", "INR Lakh"),
        (Decimal("50.0"), "lakh shares", "shares"),
    ],
)
def test_unit_conversion_roundtrip(
    amount: Decimal, unit: str, target_unit: str
) -> None:
    """Property test: converting amount to target_unit and back returns the original value."""
    converted = convert_between_units(amount, unit, target_unit)
    roundtripped = convert_between_units(converted, target_unit, unit)
    assert roundtripped == amount
