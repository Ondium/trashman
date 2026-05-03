"""Allow `python -m trashman_lib --audit`."""

from .cli import main
import sys

if __name__ == "__main__":
    sys.exit(main())
