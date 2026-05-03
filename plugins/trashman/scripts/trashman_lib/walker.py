"""Vault walker — yields FileRecord objects."""

from __future__ import annotations

import fnmatch
import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterator


@dataclass
class FileRecord:
    path: Path                  # absolute
    rel_path: str               # vault-relative (forward-slash)
    mtime: float                # epoch seconds
    size: int                   # bytes
    line_count: int
    body_hash: str              # sha256 of frontmatter-stripped, whitespace-collapsed body
    frontmatter: dict           # parsed YAML frontmatter (subset — see _parse_frontmatter)
    body: str                   # full text minus frontmatter (for drift scan in v0.2)
    errors: list[str] = field(default_factory=list)


FRONTMATTER_RE = re.compile(r"\A---\r?\n(.*?)\r?\n---\r?\n", re.DOTALL)
WHITESPACE_RE = re.compile(r"\s+")


def _parse_frontmatter(text: str) -> tuple[dict, str]:
    """Strip YAML frontmatter; return (parsed-dict, body-without-frontmatter).

    Hand-rolled: only handles `key: value` flat scalar lines. No deps.
    Anything else inside the block is preserved in the dict as raw string.
    """
    m = FRONTMATTER_RE.match(text)
    if not m:
        return {}, text
    block = m.group(1)
    body = text[m.end():]
    parsed: dict = {}
    for line in block.splitlines():
        if ":" not in line:
            continue
        key, _, val = line.partition(":")
        parsed[key.strip()] = val.strip()
    return parsed, body


def _hash_body(body: str) -> str:
    collapsed = WHITESPACE_RE.sub(" ", body).strip()
    return "sha256:" + hashlib.sha256(collapsed.encode("utf-8", errors="replace")).hexdigest()


def _matches_ignore(rel: str, patterns: list[str]) -> bool:
    """rel is forward-slash relative path. Match if any pattern matches the path
    or any directory prefix.
    """
    parts = rel.split("/")
    for pat in patterns:
        # directory-style pattern (trailing /)
        if pat.endswith("/"):
            base = pat.rstrip("/")
            if base in parts:
                return True
            continue
        # glob pattern
        if fnmatch.fnmatch(rel, pat):
            return True
        if fnmatch.fnmatch(parts[-1], pat):
            return True
    return False


def walk(vault_root: Path, scope: list[str], ignore: list[str], max_size: int = 10 * 1024 * 1024) -> Iterator[FileRecord]:
    """Walk scope dirs under vault_root, yield FileRecord per markdown file."""
    vault_root = vault_root.resolve()
    seen: set[Path] = set()
    for scope_entry in scope:
        scope_path = (vault_root / scope_entry).resolve()
        if not scope_path.exists():
            continue
        if scope_path == vault_root:
            scope_path = vault_root
        for path in scope_path.rglob("*.md"):
            if path in seen:
                continue
            seen.add(path)
            try:
                rel = path.resolve().relative_to(vault_root).as_posix()
            except ValueError:
                continue
            if _matches_ignore(rel, ignore):
                continue
            if path.is_symlink():
                yield FileRecord(
                    path=path, rel_path=rel, mtime=0.0, size=0, line_count=0,
                    body_hash="", frontmatter={}, body="",
                    errors=["symlink-skipped"],
                )
                continue
            try:
                stat = path.stat()
            except (PermissionError, FileNotFoundError) as e:
                yield FileRecord(
                    path=path, rel_path=rel, mtime=0.0, size=0, line_count=0,
                    body_hash="", frontmatter={}, body="",
                    errors=[f"stat-error:{type(e).__name__}"],
                )
                continue
            errors: list[str] = []
            body_hash = ""
            frontmatter: dict = {}
            body = ""
            line_count = 0
            if stat.st_size > max_size:
                errors.append(f"size-skipped:{stat.st_size}")
                # streaming line count only
                try:
                    with open(path, "rb") as f:
                        line_count = sum(1 for _ in f)
                except (PermissionError, OSError) as e:
                    errors.append(f"read-error:{type(e).__name__}")
            else:
                try:
                    text = path.read_text(encoding="utf-8")
                except UnicodeDecodeError:
                    errors.append("decode-error:utf-8")
                    try:
                        text = path.read_text(encoding="utf-8", errors="replace")
                    except (PermissionError, OSError) as e:
                        errors.append(f"read-error:{type(e).__name__}")
                        text = ""
                except (PermissionError, OSError) as e:
                    errors.append(f"read-error:{type(e).__name__}")
                    text = ""
                if text:
                    line_count = text.count("\n") + (0 if text.endswith("\n") or text == "" else 1)
                    frontmatter, body = _parse_frontmatter(text)
                    body_hash = _hash_body(body)

            yield FileRecord(
                path=path,
                rel_path=rel,
                mtime=stat.st_mtime,
                size=stat.st_size,
                line_count=line_count,
                body_hash=body_hash,
                frontmatter=frontmatter,
                body=body,
                errors=errors,
            )
