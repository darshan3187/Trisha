"""Entrypoint for python -m ipo_pipeline.risk."""

import sys

from ipo_pipeline.risk.cli import main

if __name__ == "__main__":
    sys.exit(main())
