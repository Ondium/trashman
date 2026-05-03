"""Config loader for `.trashman.toml`."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path


BUILTIN_IGNORE = [
    ".trashman/", ".git/", ".obsidian/", ".vscode/", ".idea/",
    "node_modules/", "__pycache__/", "venv/", ".venv/", ".env/",
]


@dataclass
class Thresholds:
    stale_yellow_days: int = 14
    stale_red_days: int = 30
    bloat_yellow_lines: int = 500
    bloat_red_lines: int = 1000
    max_findings_shown: int = 30


@dataclass
class StaleConfig:
    active_slugs: list[str] = field(default_factory=list)
    active_slugs_from_file: str | None = None


@dataclass
class TrashmanConfig:
    scope: list[str] = field(default_factory=lambda: ["./"])
    authoritative_files: list[str] = field(default_factory=list)
    orphan_source: str | None = None
    ignore: list[str] = field(default_factory=list)
    thresholds: Thresholds = field(default_factory=Thresholds)
    detectors_enabled: list[str] = field(default_factory=lambda: ["stale", "backup", "version_sprawl", "bloat"])
    stale: StaleConfig = field(default_factory=StaleConfig)
    output_report_path: str = ".trashman/report.md"
    config_dir: Path = field(default_factory=lambda: Path("."))

    @property
    def all_ignore(self) -> list[str]:
        return BUILTIN_IGNORE + list(self.ignore)


class ConfigError(Exception):
    pass


def find_config(start: Path) -> Path | None:
    """Walk up from start, return first .trashman.toml found, or None."""
    cur = start.resolve()
    home = Path.home().resolve()
    while True:
        candidate = cur / ".trashman.toml"
        if candidate.is_file():
            return candidate
        if cur == cur.parent or cur == home:
            return None
        cur = cur.parent


def load_config(path: Path) -> TrashmanConfig:
    """Load and validate `.trashman.toml`."""
    with open(path, "rb") as f:
        data = tomllib.load(f)

    cfg = TrashmanConfig(config_dir=path.parent.resolve())

    if "scope" in data:
        if not isinstance(data["scope"], list):
            raise ConfigError(f"{path}: 'scope' must be a list of strings")
        cfg.scope = list(data["scope"])

    if "authoritative_files" in data:
        cfg.authoritative_files = list(data["authoritative_files"])

    if "orphan_source" in data:
        cfg.orphan_source = str(data["orphan_source"])

    if "ignore" in data:
        cfg.ignore = list(data["ignore"])

    if "thresholds" in data:
        t = data["thresholds"]
        cfg.thresholds = Thresholds(
            stale_yellow_days=int(t.get("stale_yellow_days", 14)),
            stale_red_days=int(t.get("stale_red_days", 30)),
            bloat_yellow_lines=int(t.get("bloat_yellow_lines", 500)),
            bloat_red_lines=int(t.get("bloat_red_lines", 1000)),
            max_findings_shown=int(t.get("max_findings_shown", 30)),
        )

    if "detectors" in data:
        d = data["detectors"]
        if "enabled" in d:
            cfg.detectors_enabled = list(d["enabled"])

    if "stale" in data:
        s = data["stale"]
        cfg.stale = StaleConfig(
            active_slugs=list(s.get("active_slugs", [])),
            active_slugs_from_file=s.get("active_slugs_from_file"),
        )

    if "output" in data:
        o = data["output"]
        if "report_path" in o:
            cfg.output_report_path = str(o["report_path"])

    return cfg


EXAMPLE_TOML = """\
# trashman config — drop into vault root
scope = ["./"]
authoritative_files = []
ignore = []

[thresholds]
stale_yellow_days = 14
stale_red_days = 30
bloat_yellow_lines = 500
bloat_red_lines = 1000
max_findings_shown = 30

[detectors]
enabled = ["stale", "backup", "version_sprawl", "bloat"]

[stale]
active_slugs = []

[output]
report_path = ".trashman/report.md"
"""


def write_example(target: Path) -> None:
    """Write `.trashman.toml.example` to target dir."""
    out = target / ".trashman.toml.example"
    out.write_text(EXAMPLE_TOML, encoding="utf-8")
