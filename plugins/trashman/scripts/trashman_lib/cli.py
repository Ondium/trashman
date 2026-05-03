"""trashman CLI."""

from __future__ import annotations

import argparse
import sys
from datetime import datetime
from pathlib import Path

from . import __version__
from .config import (
    TrashmanConfig, ConfigError, find_config, load_config, write_example,
)
from .detectors import run_detectors, SEVERITY_RED, SEVERITY_YELLOW
from .report import render_report, write_report
from .walker import walk


EXIT_CLEAN = 0
EXIT_FINDINGS = 1
EXIT_CONFIG = 2
EXIT_IO = 3


def _parse_args(argv: list[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(prog="trashman", description="Vault hygiene scanner.")
    p.add_argument("--audit", action="store_true", help="Walk vault, write report.")
    p.add_argument("--init", action="store_true", help="Write .trashman.toml.example to cwd.")
    p.add_argument("--config", type=Path, help="Override config path.")
    p.add_argument("--scope", action="append", help="Override config scope (repeatable).")
    p.add_argument("--detectors", help="Comma-separated list to override config.detectors.enabled.")
    p.add_argument("--version", action="version", version=f"trashman {__version__}")
    return p.parse_args(argv)


def _apply_overrides(cfg: TrashmanConfig, args: argparse.Namespace) -> TrashmanConfig:
    if args.scope:
        cfg.scope = list(args.scope)
    if args.detectors:
        cfg.detectors_enabled = [d.strip() for d in args.detectors.split(",") if d.strip()]
    return cfg


def _run_audit(cfg: TrashmanConfig) -> int:
    vault_root = cfg.config_dir
    records = list(walk(vault_root, cfg.scope, cfg.all_ignore))
    findings = run_detectors(records, cfg)

    text = render_report(findings, files_scanned=len(records), cfg=cfg)
    out_path = (vault_root / cfg.output_report_path).resolve()
    try:
        write_report(text, out_path)
    except OSError as e:
        print(f"trashman: cannot write report to {out_path}: {e}", file=sys.stderr)
        return EXIT_IO

    counts_red = sum(1 for f in findings if f.severity == SEVERITY_RED)
    counts_yellow = sum(1 for f in findings if f.severity == SEVERITY_YELLOW)
    print(f"trashman: scanned {len(records)} files, "
          f"{len(findings)} findings (red={counts_red}, yellow={counts_yellow})")
    print(f"trashman: report written to {out_path}")
    return EXIT_FINDINGS if findings else EXIT_CLEAN


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv if argv is not None else sys.argv[1:])

    if args.init:
        target = Path.cwd()
        write_example(target)
        print(f"trashman: wrote {target / '.trashman.toml.example'}")
        return EXIT_CLEAN

    if not args.audit:
        print("trashman: no action specified. Pass --audit or --init.", file=sys.stderr)
        return EXIT_CONFIG

    config_path = args.config
    if config_path is None:
        config_path = find_config(Path.cwd())
    if config_path is None:
        # Use defaults rooted at cwd
        cfg = TrashmanConfig(config_dir=Path.cwd().resolve())
    else:
        try:
            cfg = load_config(config_path)
        except (ConfigError, OSError) as e:
            print(f"trashman: config error in {config_path}: {e}", file=sys.stderr)
            return EXIT_CONFIG

    cfg = _apply_overrides(cfg, args)
    return _run_audit(cfg)


if __name__ == "__main__":
    sys.exit(main())
