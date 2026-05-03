"""HR-22 enforcement: every text-mode `open()` / `read_text` / `write_text`
call must pass `encoding="utf-8"`. CI assertion blocks merge on violation.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

# Match `open(...)`, `Path(...).write_text(...)`, `Path(...).read_text(...)`,
# `<var>.write_text(...)`, `<var>.read_text(...)` calls that do NOT include
# `encoding=`. False positives possible on multi-line calls or `mode='b'`
# streams; flagged for manual review.
PATTERNS = [
    (re.compile(r"\bopen\s*\([^)]*\)"), "open"),
    (re.compile(r"\.read_text\s*\([^)]*\)"), "read_text"),
    (re.compile(r"\.write_text\s*\([^)]*\)"), "write_text"),
]


def check_file(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8")
    errors: list[str] = []
    for line_no, line in enumerate(text.splitlines(), 1):
        for regex, fn in PATTERNS:
            for m in regex.finditer(line):
                call = m.group(0)
                # Skip binary-mode opens (have `'rb'` / `'wb'` / `'ab'`)
                if fn == "open" and re.search(r"['\"][rwax+]?b[+]?['\"]", call):
                    continue
                if "encoding=" in call:
                    continue
                errors.append(f"{path}:{line_no}: {fn} without encoding= → {call.strip()}")
    return errors


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: check_utf8.py <dir-or-file> ...", file=sys.stderr)
        return 2
    all_errors: list[str] = []
    for arg in sys.argv[1:]:
        root = Path(arg)
        files = [root] if root.is_file() else list(root.rglob("*.py"))
        for f in files:
            all_errors.extend(check_file(f))
    if all_errors:
        print("HR-22 violations:")
        for e in all_errors:
            print(" ", e)
        return 1
    print(f"HR-22: {len(sys.argv) - 1} target(s) clean")
    return 0


if __name__ == "__main__":
    sys.exit(main())
