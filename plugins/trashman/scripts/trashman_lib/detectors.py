"""v0.1.0 detectors: stale, backup, version_sprawl, bloat."""

from __future__ import annotations

import hashlib
import re
import time
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from .config import TrashmanConfig
from .walker import FileRecord


SEVERITY_RED = "red"
SEVERITY_YELLOW = "yellow"
SEVERITY_GREEN = "green"


@dataclass
class Finding:
    rule: str          # "stale" / "backup" / "version_sprawl" / "bloat"
    severity: str      # "red" / "yellow" / "green"
    rel_path: str      # vault-relative file
    detail: str        # one-line human description
    extra: dict        # rule-specific extras (e.g., {"days_stale": 17})


# ---------- stale ----------

def _resolve_active_slugs(cfg: TrashmanConfig) -> set[str]:
    slugs = set(cfg.stale.active_slugs)
    src = cfg.stale.active_slugs_from_file
    if src:
        path = (cfg.config_dir / src)
        try:
            text = path.read_text(encoding="utf-8")
        except (FileNotFoundError, PermissionError, OSError, UnicodeDecodeError):
            return slugs
        # Match `session_name: <slug>` OR `**session_name:** <slug>` OR `deliverable_slug: <slug>`
        for pat in (
            r"^session_name:\s*(\S+)\s*$",
            r"^\*\*session_name:\*\*\s*(\S+)\s*$",
            r"^deliverable_slug:\s*(\S+)\s*$",
            r"^\*\*deliverable_slug:\*\*\s*(\S+)\s*$",
        ):
            for m in re.finditer(pat, text, flags=re.MULTILINE):
                slugs.add(m.group(1).strip())
    return slugs


def detect_stale(records: list[FileRecord], cfg: TrashmanConfig, now: float | None = None) -> list[Finding]:
    """Flag files older than thresholds, exempting active slugs in now/."""
    if now is None:
        now = time.time()
    yellow_secs = cfg.thresholds.stale_yellow_days * 86400
    red_secs = cfg.thresholds.stale_red_days * 86400
    active = _resolve_active_slugs(cfg)
    findings: list[Finding] = []
    for rec in records:
        age = now - rec.mtime
        if age < yellow_secs:
            continue
        # Exempt only files under */now/ whose stem matches an active slug
        parts = rec.rel_path.split("/")
        if "now" in parts:
            stem = Path(rec.rel_path).stem
            if stem in active:
                continue
        days = int(age // 86400)
        if age >= red_secs:
            sev = SEVERITY_RED
        else:
            sev = SEVERITY_YELLOW
        findings.append(Finding(
            rule="stale",
            severity=sev,
            rel_path=rec.rel_path,
            detail=f"{rec.size} bytes, {days} days stale",
            extra={"days_stale": days, "size": rec.size},
        ))
    return findings


# ---------- backup ----------

BACKUP_SUFFIXES = (".original.md", ".bak.md", ".backup.md", ".bak", ".backup")


def _strip_backup_suffix(rel_path: str) -> str | None:
    for suf in BACKUP_SUFFIXES:
        if rel_path.endswith(suf):
            return rel_path[: -len(suf)] + ".md" if not suf.endswith(".md") else rel_path[: -len(suf)] + ".md"
    return None


def detect_backup(records: list[FileRecord], cfg: TrashmanConfig) -> list[Finding]:
    """Flag files with backup-suffix names. Sibling presence and hash/size
    equivalence are reported but do not gate the flag — by convention,
    `.original.md` / `.bak.md` / `.backup.md` are always disposable backups.
    """
    by_rel = {r.rel_path: r for r in records}
    findings: list[Finding] = []
    for rec in records:
        sibling_rel = _strip_backup_suffix(rec.rel_path)
        if sibling_rel is None:
            continue
        sibling = by_rel.get(sibling_rel)
        if sibling is None:
            findings.append(Finding(
                rule="backup",
                severity=SEVERITY_YELLOW,
                rel_path=rec.rel_path,
                detail="backup file with no live sibling",
                extra={"sibling": None},
            ))
            continue
        hash_equal = bool(rec.body_hash) and rec.body_hash == sibling.body_hash
        byte_shorter = rec.size <= sibling.size
        findings.append(Finding(
            rule="backup",
            severity=SEVERITY_YELLOW,
            rel_path=rec.rel_path,
            detail=f"backup of {sibling_rel} (hash_equal={hash_equal}, byte_shorter={byte_shorter})",
            extra={"sibling": sibling_rel, "hash_equal": hash_equal, "byte_shorter": byte_shorter},
        ))
    return findings


# ---------- version_sprawl ----------

VERSION_RE = re.compile(r"^(?P<base>.+?)-v(?P<n>\d+)\.md$")


def detect_version_sprawl(records: list[FileRecord], cfg: TrashmanConfig) -> list[Finding]:
    """Group <base>-vN.md by base. Flag all but highest-N when canonical <base>.md
    sibling exists.
    """
    by_rel = {r.rel_path: r for r in records}
    groups: dict[str, list[tuple[int, FileRecord]]] = defaultdict(list)
    for rec in records:
        name = Path(rec.rel_path).name
        parent = str(Path(rec.rel_path).parent).replace("\\", "/")
        m = VERSION_RE.match(name)
        if not m:
            continue
        base = m.group("base")
        canonical_rel = f"{parent}/{base}.md" if parent != "." else f"{base}.md"
        if canonical_rel not in by_rel:
            continue
        groups[canonical_rel].append((int(m.group("n")), rec))
    findings: list[Finding] = []
    for canonical, members in groups.items():
        if not members:
            continue
        members.sort(key=lambda x: x[0])
        # Flag every -vN; canonical itself is not flagged.
        for n, rec in members:
            findings.append(Finding(
                rule="version_sprawl",
                severity=SEVERITY_YELLOW,
                rel_path=rec.rel_path,
                detail=f"version sprawl alongside canonical {canonical}",
                extra={"canonical": canonical, "version": n},
            ))
    return findings


# ---------- bloat ----------

def detect_bloat(records: list[FileRecord], cfg: TrashmanConfig) -> list[Finding]:
    """Flag files exceeding line-count thresholds."""
    yellow = cfg.thresholds.bloat_yellow_lines
    red = cfg.thresholds.bloat_red_lines
    findings: list[Finding] = []
    for rec in records:
        if rec.line_count >= red:
            sev = SEVERITY_RED
        elif rec.line_count >= yellow:
            sev = SEVERITY_YELLOW
        else:
            continue
        findings.append(Finding(
            rule="bloat",
            severity=sev,
            rel_path=rec.rel_path,
            detail=f"{rec.line_count} lines",
            extra={"lines": rec.line_count},
        ))
    return findings


# ---------- registry ----------

DETECTOR_REGISTRY = {
    "stale": detect_stale,
    "backup": detect_backup,
    "version_sprawl": detect_version_sprawl,
    "bloat": detect_bloat,
}


def run_detectors(records: list[FileRecord], cfg: TrashmanConfig, now: float | None = None) -> list[Finding]:
    findings: list[Finding] = []
    for name in cfg.detectors_enabled:
        fn = DETECTOR_REGISTRY.get(name)
        if fn is None:
            continue
        if name == "stale":
            findings.extend(fn(records, cfg, now=now))
        else:
            findings.extend(fn(records, cfg))
    return findings
