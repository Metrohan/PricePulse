#!/usr/bin/env python3
"""Local wrapper for backend fixed-user provisioning."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.seed import main  # noqa: E402


if __name__ == "__main__":
    main()
