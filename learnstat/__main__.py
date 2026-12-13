"""``python -m learnstat`` runs the same command-line tool as ``learnstat``."""

import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())
