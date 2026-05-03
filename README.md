# trashman

Vault hygiene scanner for Claude Code. Walks any markdown vault, finds stale files, version sprawl, content backups, and bloat. Emits a Claude-readable report. v0.1.0 is audit-only — no deletes.

Made for Obsidian-style knowledge vaults and Claude Code working-state directories. Different from build-artifact cleanup tools (`node_modules`, Docker prunes) — `trashman` targets the markdown lifecycle.

## Install (Claude Code plugin)

```
/plugin marketplace add Ondium/trashman
/plugin install trashman@trashman
```

Then in any vault:

```
cd /path/to/your/vault
python ~/.claude/plugins/cache/trashman/trashman/*/plugins/trashman/scripts/trashman.py --init
# Edit the generated .trashman.toml.example → .trashman.toml
/trashman
```

## Detectors (v0.1.0)

| Rule | Trigger | Severity |
|---|---|---|
| `stale` | mtime ≥ `stale_yellow_days` (default 14) / `stale_red_days` (30) | yellow / red |
| `backup` | filename ends `.original.md`, `.bak.md`, `.backup.md`, `.bak`, `.backup` | yellow |
| `version_sprawl` | `<base>-vN.md` alongside canonical `<base>.md` | yellow |
| `bloat` | line count ≥ `bloat_yellow_lines` (default 500) / `bloat_red_lines` (1000) | yellow / red |

Stale-detector exempts files in `now/<slug>.md` whose slug is in the `[stale] active_slugs` list (or read from `[stale] active_slugs_from_file`).

## Config (`.trashman.toml`)

```toml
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
active_slugs = []                        # exempt now/<slug>.md from stale flags
# active_slugs_from_file = "system/context/session-deliverable.md"

[output]
report_path = ".trashman/report.md"
```

## CLI

```
python <path-to>/trashman.py --audit
python <path-to>/trashman.py --init
python <path-to>/trashman.py --audit --scope path/to/scope
python <path-to>/trashman.py --audit --detectors stale,bloat
```

Exit codes: `0` clean, `1` findings, `2` config error, `3` IO error.

## Roadmap

- **v0.2.0** — `dupes`, `drift`, `orphans`, `memory_orphans`. Drift = same dollar / date / case-number value appearing in multiple files when canonical source is named in `authoritative_files`.
- **v0.3.0** — `--apply` interactive mode (delete, archive, merge-diff, expire). `send2trash` graceful-degrade.
- **v0.4.0** — PyPI publish (`pipx install trashman`). Optional Stop-hook to track `last_viewed`.

## Inspiration

Caveman ([juliusbrussee/caveman](https://github.com/juliusbrussee/caveman)) pioneered the Claude-Code-plugin-as-distribution-channel pattern this project borrows from.

## License

MIT.
