"""Deterministic unit normalization and exact currency conversion for IPO financial data."""

import re
from decimal import Decimal, InvalidOperation
from enum import StrEnum
from typing import NamedTuple


class CanonicalUnit(StrEnum):
    """Canonical internal units for financial metrics and share amounts."""

    INR = "INR"
    SHARES = "shares"
    PERCENT = "%"


class UnitCategory(StrEnum):
    """Classification of measured quantities."""

    CURRENCY = "currency"
    COUNT = "count"
    PERCENTAGE = "percentage"


class UnitConversionError(ValueError):
    """Base exception for unit normalization failures."""


class MissingUnitError(UnitConversionError):
    """Raised when an operation requires an explicit unit but none was provided."""


class UnrecognizedUnitError(UnitConversionError):
    """Raised when a unit string cannot be mapped to any known conversion definition."""


class IncompatibleUnitError(UnitConversionError):
    """Raised when attempting to convert between different unit categories (e.g., currency to shares)."""


class UnitDefinition(NamedTuple):
    canonical_unit: CanonicalUnit
    category: UnitCategory
    multiplier: Decimal  # Multiplier to reach the canonical base unit


# Standard conversion definitions for Indian corporate offer documents (exact multipliers)
# 1 Lakh = 100,000; 1 Crore = 10,000,000 (100 Lakh); 1 Million = 1,000,000 (10 Lakh)
UNIT_REGISTRY: dict[str, UnitDefinition] = {
    # Currency - Base INR
    "inr": UnitDefinition(CanonicalUnit.INR, UnitCategory.CURRENCY, Decimal("1")),
    "rupee": UnitDefinition(CanonicalUnit.INR, UnitCategory.CURRENCY, Decimal("1")),
    "rupees": UnitDefinition(CanonicalUnit.INR, UnitCategory.CURRENCY, Decimal("1")),
    "rs": UnitDefinition(CanonicalUnit.INR, UnitCategory.CURRENCY, Decimal("1")),
    "rs.": UnitDefinition(CanonicalUnit.INR, UnitCategory.CURRENCY, Decimal("1")),
    "₹": UnitDefinition(CanonicalUnit.INR, UnitCategory.CURRENCY, Decimal("1")),
    # Currency - Thousands
    "inr thousand": UnitDefinition(
        CanonicalUnit.INR, UnitCategory.CURRENCY, Decimal("1000")
    ),
    "thousand": UnitDefinition(
        CanonicalUnit.INR, UnitCategory.CURRENCY, Decimal("1000")
    ),
    "thousands": UnitDefinition(
        CanonicalUnit.INR, UnitCategory.CURRENCY, Decimal("1000")
    ),
    # Currency - Lakhs (100,000)
    "inr lakh": UnitDefinition(
        CanonicalUnit.INR, UnitCategory.CURRENCY, Decimal("100000")
    ),
    "inr lakhs": UnitDefinition(
        CanonicalUnit.INR, UnitCategory.CURRENCY, Decimal("100000")
    ),
    "lakh": UnitDefinition(CanonicalUnit.INR, UnitCategory.CURRENCY, Decimal("100000")),
    "lakhs": UnitDefinition(
        CanonicalUnit.INR, UnitCategory.CURRENCY, Decimal("100000")
    ),
    "lacs": UnitDefinition(CanonicalUnit.INR, UnitCategory.CURRENCY, Decimal("100000")),
    "lac": UnitDefinition(CanonicalUnit.INR, UnitCategory.CURRENCY, Decimal("100000")),
    # Currency - Millions (1,000,000)
    "inr million": UnitDefinition(
        CanonicalUnit.INR, UnitCategory.CURRENCY, Decimal("1000000")
    ),
    "inr millions": UnitDefinition(
        CanonicalUnit.INR, UnitCategory.CURRENCY, Decimal("1000000")
    ),
    "million": UnitDefinition(
        CanonicalUnit.INR, UnitCategory.CURRENCY, Decimal("1000000")
    ),
    "millions": UnitDefinition(
        CanonicalUnit.INR, UnitCategory.CURRENCY, Decimal("1000000")
    ),
    "mn": UnitDefinition(CanonicalUnit.INR, UnitCategory.CURRENCY, Decimal("1000000")),
    # Currency - Crores (10,000,000)
    "inr crore": UnitDefinition(
        CanonicalUnit.INR, UnitCategory.CURRENCY, Decimal("10000000")
    ),
    "inr crores": UnitDefinition(
        CanonicalUnit.INR, UnitCategory.CURRENCY, Decimal("10000000")
    ),
    "crore": UnitDefinition(
        CanonicalUnit.INR, UnitCategory.CURRENCY, Decimal("10000000")
    ),
    "crores": UnitDefinition(
        CanonicalUnit.INR, UnitCategory.CURRENCY, Decimal("10000000")
    ),
    "cr": UnitDefinition(CanonicalUnit.INR, UnitCategory.CURRENCY, Decimal("10000000")),
    "cr.": UnitDefinition(
        CanonicalUnit.INR, UnitCategory.CURRENCY, Decimal("10000000")
    ),
    # Currency - Billions (1,000,000,000)
    "inr billion": UnitDefinition(
        CanonicalUnit.INR, UnitCategory.CURRENCY, Decimal("1000000000")
    ),
    "billion": UnitDefinition(
        CanonicalUnit.INR, UnitCategory.CURRENCY, Decimal("1000000000")
    ),
    "bn": UnitDefinition(
        CanonicalUnit.INR, UnitCategory.CURRENCY, Decimal("1000000000")
    ),
    # Shares / Quantity Counts
    "shares": UnitDefinition(CanonicalUnit.SHARES, UnitCategory.COUNT, Decimal("1")),
    "share": UnitDefinition(CanonicalUnit.SHARES, UnitCategory.COUNT, Decimal("1")),
    "equity shares": UnitDefinition(
        CanonicalUnit.SHARES, UnitCategory.COUNT, Decimal("1")
    ),
    "equity share": UnitDefinition(
        CanonicalUnit.SHARES, UnitCategory.COUNT, Decimal("1")
    ),
    "lakh shares": UnitDefinition(
        CanonicalUnit.SHARES, UnitCategory.COUNT, Decimal("100000")
    ),
    "crore shares": UnitDefinition(
        CanonicalUnit.SHARES, UnitCategory.COUNT, Decimal("10000000")
    ),
    "million shares": UnitDefinition(
        CanonicalUnit.SHARES, UnitCategory.COUNT, Decimal("1000000")
    ),
    # Percentage
    "%": UnitDefinition(CanonicalUnit.PERCENT, UnitCategory.PERCENTAGE, Decimal("1")),
    "percent": UnitDefinition(
        CanonicalUnit.PERCENT, UnitCategory.PERCENTAGE, Decimal("1")
    ),
    "percentage": UnitDefinition(
        CanonicalUnit.PERCENT, UnitCategory.PERCENTAGE, Decimal("1")
    ),
}


class NormalizedValue(NamedTuple):
    """Container for a strictly normalized monetary or quantity figure."""

    raw_value: Decimal
    raw_unit: str
    canonical_value: Decimal
    canonical_unit: CanonicalUnit
    category: UnitCategory


def clean_numeric_str(val_str: str) -> str:
    """Strip currency symbols, commas, and formatting noise while preserving signs and decimals."""
    cleaned = val_str.replace(",", "").replace(" ", "").strip()
    # Remove leading currency markers if present in string
    cleaned = re.sub(r"^[₹$£€]|^(?:rs\.?|inr)\s*", "", cleaned, flags=re.I)
    return cleaned.strip()


def parse_to_decimal(value: int | float | str | Decimal) -> Decimal:
    """Convert input into an exact decimal.Decimal, rejecting non-numeric representations."""
    if isinstance(value, Decimal):
        return value
    if isinstance(value, int):
        return Decimal(value)
    if isinstance(value, float):
        # Convert via string representation to prevent IEEE 754 precision artifacts
        return Decimal(str(value))
    if isinstance(value, str):
        cleaned = clean_numeric_str(value)
        if not cleaned:
            raise ValueError("Cannot parse empty numeric string to Decimal.")
        try:
            return Decimal(cleaned)
        except InvalidOperation as e:
            raise ValueError(
                f"Invalid numeric string '{value}' for Decimal: {e}"
            ) from e
    raise TypeError(f"Unsupported value type for Decimal conversion: {type(value)}")


def normalize_unit_string(unit: str) -> str:
    """Normalize unit formatting for dictionary lookup."""
    u = unit.strip().lower()
    # Replace multiple spaces with a single space
    u = re.sub(r"\s+", " ", u)
    # Strip wrapping parentheses or brackets: e.g. "(in ₹ million)" -> "inr million"
    u = re.sub(r"^\((?:in\s+)?|\)$", "", u).strip()
    u = u.replace("₹", "inr ").strip()
    u = re.sub(r"\s+", " ", u)
    return u


def lookup_unit(unit: str | None) -> tuple[str, UnitDefinition]:
    """Look up a unit string in the registry, returning normalized key and definition."""
    if not unit or not unit.strip():
        raise MissingUnitError("Unit is missing or empty; cannot normalize value.")

    norm_key = normalize_unit_string(unit)
    defn = UNIT_REGISTRY.get(norm_key)

    if defn is None:
        # Check sub-patterns, e.g. "in inr crore", "rs. in lakhs"
        cleaned_key = re.sub(r"^(?:in|rs\.?)\s+", "", norm_key).strip()
        defn = UNIT_REGISTRY.get(cleaned_key)
        if defn is not None:
            norm_key = cleaned_key

    if defn is None:
        raise UnrecognizedUnitError(
            f"Unrecognized unit '{unit}'. Must be one of standard Indian financial units "
            f"(e.g., 'INR', 'INR Lakh', 'INR Crore', 'INR Million', 'shares', '%')."
        )

    return norm_key, defn


def normalize_to_canonical(
    value: int | float | str | Decimal | None,
    unit: str | None,
) -> NormalizedValue | None:
    """Convert any supported quantity to its canonical base unit using exact Decimal arithmetic.

    Returns None if value is None.
    Raises MissingUnitError if unit is None and value is not None.
    Raises UnrecognizedUnitError if unit cannot be resolved.
    """
    if value is None:
        return None

    dec_val = parse_to_decimal(value)
    norm_key, defn = lookup_unit(unit)

    canonical_val = dec_val * defn.multiplier
    return NormalizedValue(
        raw_value=dec_val,
        raw_unit=norm_key,
        canonical_value=canonical_val,
        canonical_unit=defn.canonical_unit,
        category=defn.category,
    )


def convert_between_units(
    value: int | float | str | Decimal,
    from_unit: str,
    to_unit: str,
) -> Decimal:
    """Convert an amount from one unit directly to another within the same category."""
    dec_val = parse_to_decimal(value)
    _, from_defn = lookup_unit(from_unit)
    _, to_defn = lookup_unit(to_unit)

    if from_defn.category != to_defn.category:
        raise IncompatibleUnitError(
            f"Cannot convert between {from_defn.category.value} ('{from_unit}') "
            f"and {to_defn.category.value} ('{to_unit}')."
        )

    canonical_amount = dec_val * from_defn.multiplier
    return canonical_amount / to_defn.multiplier


def detect_mixed_units(units: list[str]) -> list[str]:
    """Scan a collection of units from a single statement and return unique conflicting unit denominations.

    Returns an empty list if all units belong to the same denomination (same multiplier) or if empty/uniform.
    """
    multiplier_to_keys: dict[Decimal, set[str]] = {}
    for u in units:
        if not u or not u.strip():
            continue
        try:
            norm_key, defn = lookup_unit(u)
            if defn.category == UnitCategory.CURRENCY:
                multiplier_to_keys.setdefault(defn.multiplier, set()).add(norm_key)
        except UnitConversionError:
            continue

    if len(multiplier_to_keys) <= 1:
        return []

    all_conflicts: set[str] = set()
    for keys in multiplier_to_keys.values():
        all_conflicts.update(keys)
    return sorted(all_conflicts)
