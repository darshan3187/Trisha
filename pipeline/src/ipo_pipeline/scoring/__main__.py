"""Entrypoint for python -m ipo_pipeline.scoring."""

import sys

from ipo_pipeline.scoring.cli import main

if __name__ == "__main__":
    sys.exit(main())
