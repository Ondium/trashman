"""Pytest fixtures: build a synthetic sample_vault with controlled mtimes."""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

import pytest


# Make `trashman_lib` importable from `plugins/trashman/scripts/`
_REPO_ROOT = Path(__file__).resolve().parents[1]
_SCRIPTS_DIR = _REPO_ROOT / "plugins" / "trashman" / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))


def _write(path: Path, body: str, mtime: float | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")
    if mtime is not None:
        os.utime(path, (mtime, mtime))


@pytest.fixture
def now_ts() -> float:
    """Reference 'now' for relative mtime calculations."""
    return time.time()


@pytest.fixture
def sample_vault(tmp_path: Path, now_ts: float) -> Path:
    """Build the spec fixture vault under tmp_path. Returns vault root.

    Asserted findings (v0.1.0):
      stale: 1 yellow (stale-yellow.md, 14d) + 1 red (stale-red.md, 35d)
      backup: 2 yellows (notes.original.md, notes.bak.md)
      version_sprawl: 2 yellows (retro-W01-v2.md, retro-W01-v3.md)
      bloat: 1 yellow (medium-bloat.md, 600 lines) + 1 red (giant-bloat.md, 1500 lines)
      total = 8
    """
    root = tmp_path / "sample_vault"
    ctx = root / "system" / "context"
    now = root / "system" / "context" / "now"

    day = 86400

    # `.trashman.toml` enabling all v0.1.0 detectors
    _write(root / ".trashman.toml", (
        'scope = ["system/"]\n'
        'authoritative_files = []\n'
        'ignore = []\n'
        '\n'
        '[thresholds]\n'
        'stale_yellow_days = 14\n'
        'stale_red_days = 30\n'
        'bloat_yellow_lines = 500\n'
        'bloat_red_lines = 1000\n'
        'max_findings_shown = 30\n'
        '\n'
        '[detectors]\n'
        'enabled = ["stale", "backup", "version_sprawl", "bloat"]\n'
        '\n'
        '[stale]\n'
        'active_slugs = ["active-work"]\n'
    ))

    # now/ files
    _write(now / "active-work.md", "active body\n", mtime=now_ts - 1 * day)         # exempt by slug
    _write(now / "stale-yellow.md", "yellow body\n", mtime=now_ts - 14 * day)       # → yellow stale
    _write(now / "stale-red.md", "red body\n", mtime=now_ts - 35 * day)             # → red stale

    # backups (canonical + backups)
    canonical = "canonical body line\nsecond line\n"
    _write(now / "notes.md", canonical, mtime=now_ts - 1 * day)
    _write(now / "notes.original.md", canonical, mtime=now_ts - 1 * day)            # → backup yellow (hash eq)
    _write(now / "notes.bak.md", "stub\n", mtime=now_ts - 1 * day)                  # → backup yellow (byte shorter)

    # version sprawl
    _write(ctx / "retro-W01.md", "canonical retro\n", mtime=now_ts - 1 * day)
    _write(ctx / "retro-W01-v2.md", "v2 body\n", mtime=now_ts - 1 * day)            # → sprawl yellow
    _write(ctx / "retro-W01-v3.md", "v3 body\n", mtime=now_ts - 1 * day)            # → sprawl yellow
    _write(ctx / "retro-latest.md", "pointer\n", mtime=now_ts - 1 * day)            # NOT flagged

    # bloat
    _write(ctx / "small-file.md", "x\n" * 50, mtime=now_ts - 1 * day)               # 50 lines, not flagged
    _write(ctx / "medium-bloat.md", "x\n" * 600, mtime=now_ts - 1 * day)            # 600 → yellow
    _write(ctx / "giant-bloat.md", "x\n" * 1500, mtime=now_ts - 1 * day)            # 1500 → red

    return root
