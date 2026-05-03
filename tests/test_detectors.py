"""v0.1.0 detector tests against sample_vault fixture."""

from __future__ import annotations

from pathlib import Path

from trashman_lib.config import find_config, load_config
from trashman_lib.detectors import run_detectors, SEVERITY_RED, SEVERITY_YELLOW
from trashman_lib.walker import walk


def _audit(vault_root: Path, now_ts: float):
    cfg = load_config(find_config(vault_root))
    records = list(walk(vault_root, cfg.scope, cfg.all_ignore))
    findings = run_detectors(records, cfg, now=now_ts)
    return records, findings


def _by_rule(findings, rule: str):
    return [f for f in findings if f.rule == rule]


def test_stale(sample_vault, now_ts):
    _, findings = _audit(sample_vault, now_ts)
    stale = _by_rule(findings, "stale")
    yellows = [f for f in stale if f.severity == SEVERITY_YELLOW]
    reds = [f for f in stale if f.severity == SEVERITY_RED]
    assert len(yellows) == 1, [f.rel_path for f in stale]
    assert len(reds) == 1, [f.rel_path for f in stale]
    assert "stale-yellow.md" in yellows[0].rel_path
    assert "stale-red.md" in reds[0].rel_path


def test_backup(sample_vault, now_ts):
    _, findings = _audit(sample_vault, now_ts)
    backups = _by_rule(findings, "backup")
    flagged = sorted(f.rel_path for f in backups)
    assert len(backups) == 2, flagged
    assert any("notes.original.md" in p for p in flagged)
    assert any("notes.bak.md" in p for p in flagged)


def test_version_sprawl(sample_vault, now_ts):
    _, findings = _audit(sample_vault, now_ts)
    sprawl = _by_rule(findings, "version_sprawl")
    flagged = sorted(f.rel_path for f in sprawl)
    assert len(sprawl) == 2, flagged
    assert any("retro-W01-v2.md" in p for p in flagged)
    assert any("retro-W01-v3.md" in p for p in flagged)
    assert not any(p.endswith("retro-W01.md") for p in flagged)
    assert not any("retro-latest.md" in p for p in flagged)


def test_bloat(sample_vault, now_ts):
    _, findings = _audit(sample_vault, now_ts)
    bloat = _by_rule(findings, "bloat")
    yellows = [f for f in bloat if f.severity == SEVERITY_YELLOW]
    reds = [f for f in bloat if f.severity == SEVERITY_RED]
    assert len(yellows) == 1, [(f.rel_path, f.extra) for f in bloat]
    assert len(reds) == 1, [(f.rel_path, f.extra) for f in bloat]
    assert "medium-bloat.md" in yellows[0].rel_path
    assert "giant-bloat.md" in reds[0].rel_path


def test_total_findings(sample_vault, now_ts):
    _, findings = _audit(sample_vault, now_ts)
    # 2 stale + 2 backup + 2 sprawl + 2 bloat = 8
    assert len(findings) == 8, [
        f"{f.rule}/{f.severity}/{f.rel_path}" for f in findings
    ]


def test_exempt_active_slug(sample_vault, now_ts):
    """active-work.md is exempt via active_slugs in toml — but it isn't stale anyway.
    Make it stale and re-confirm exemption.
    """
    import os
    p = sample_vault / "system" / "context" / "now" / "active-work.md"
    os.utime(p, (now_ts - 40 * 86400, now_ts - 40 * 86400))
    _, findings = _audit(sample_vault, now_ts)
    stale = _by_rule(findings, "stale")
    assert not any("active-work.md" in f.rel_path for f in stale), [f.rel_path for f in stale]


def test_exit_clean_no_findings(tmp_path, now_ts):
    """Empty vault → zero findings, zero rules fire."""
    root = tmp_path / "empty_vault"
    (root / "system").mkdir(parents=True)
    (root / ".trashman.toml").write_text(
        'scope = ["system/"]\n[detectors]\nenabled = ["stale","backup","version_sprawl","bloat"]\n',
        encoding="utf-8",
    )
    _, findings = _audit(root, now_ts)
    assert findings == []
