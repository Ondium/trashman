#!/usr/bin/env python
"""trashman CLI entry point — wraps trashman_lib.cli for plugin invocation."""

import os
import sys
from pathlib import Path

# Make trashman_lib importable when this script is invoked directly
# (e.g., `python /path/to/trashman.py --audit`), without requiring `pip install`.
_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from trashman_lib.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
