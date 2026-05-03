"""Markdown report emitter."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from pathlib import Path

from .config import TrashmanConfig
from .detectors import Finding, SEVERITY_RED, SEVERITY_YELLOW, SEVERITY_GREEN


SECTION_BY_RULE = {
    "stale": "Stale (low-activity files)",
    "backup": "Take to curb (delete candidates)",
    "version_sprawl": "Version sprawl",
    "bloat": "Bloat (compress / split)",
}

SEVERITY_ICON = {SEVERITY_RED: "🔴", SEVERITY_YELLOW: "🟡", SEVERITY_GREEN: "🟢"}


def render_report(
    findings: list[Finding],
    files_scanned: int,
    cfg: TrashmanConfig,
    generated_at: datetime | None = None,
) -> str:
    if generated_at is None:
        generated_at = datetime.now()

    counts = defaultdict(int)
    for f in findings:
        counts[f.severity] += 1

    scope_str = ", ".join(cfg.scope)
    header = (
        f"# Trashman Audit — {generated_at:%Y-%m-%d %H:%M}\n"
        f"**Scope:** {scope_str}  |  **Files scanned:** {files_scanned}  |  "
        f"**Findings:** {len(findings)} "
        f"(red: {counts[SEVERITY_RED]}, yellow: {counts[SEVERITY_YELLOW]})\n"
    )

    if not findings:
        return header + "\nVault clean — zero findings.\n"

    by_rule: dict[str, list[Finding]] = defaultdict(list)
    for f in findings:
        by_rule[f.rule].append(f)

    sev_order = {SEVERITY_RED: 0, SEVERITY_YELLOW: 1, SEVERITY_GREEN: 2}
    parts: list[str] = [header]

    for rule in ("backup", "version_sprawl", "bloat", "stale"):
        items = by_rule.get(rule)
        if not items:
            continue
        items.sort(key=lambda f: (sev_order.get(f.severity, 9), f.rel_path))
        title = SECTION_BY_RULE.get(rule, rule)
        parts.append(f"\n## {title}\n")
        max_shown = cfg.thresholds.max_findings_shown
        for f in items[:max_shown]:
            icon = SEVERITY_ICON.get(f.severity, "")
            parts.append(f"- {icon} `{f.rel_path}` — {f.detail}\n")
        if len(items) > max_shown:
            parts.append(f"- ... and {len(items) - max_shown} more (raise `max_findings_shown` to see all)\n")

    # Per-file roll-up
    by_file: dict[str, list[Finding]] = defaultdict(list)
    for f in findings:
        by_file[f.rel_path].append(f)
    multi_flag = {p: fs for p, fs in by_file.items() if len(fs) > 1}
    if multi_flag:
        parts.append("\n## Per-file roll-up (multi-flagged)\n")
        for path, flags in sorted(multi_flag.items()):
            top_sev = min(flags, key=lambda f: sev_order.get(f.severity, 9)).severity
            icon = SEVERITY_ICON.get(top_sev, "")
            rules = ", ".join(sorted({f.rule for f in flags}))
            parts.append(f"- {icon} `{path}` — {rules}\n")

    parts.append(
        "\n## Apply\n"
        "Run: `trashman --apply` (v0.3.0+, not yet shipped)\n"
        "Report regenerates each `--audit` invocation.\n"
    )
    return "".join(parts)


def write_report(text: str, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(text, encoding="utf-8")
