"""Smoke test for ipo_pipeline package import and versioning."""

import ipo_pipeline


def test_import_and_version() -> None:
    """Verify that ipo_pipeline imports successfully and provides a valid version."""
    assert ipo_pipeline.__version__ == "0.1.0"
