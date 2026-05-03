# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] — 2026-05-03

### Added
- Vault walker (`walker.py`) with hash, mtime, line-count, frontmatter parse
- Four audit detectors: `stale`, `backup`, `version_sprawl`, `bloat`
- Markdown report emitter with severity tiers (red / yellow / green) and per-file roll-up
- `.trashman.toml` config loader (stdlib `tomllib`, walk-up resolution)
- CLI: `--audit`, `--init`, `--scope`, `--detectors`, `--config`, `--version`
- Plugin packaging: `marketplace.json`, `plugin.json`, `SKILL.md` for `/plugin marketplace add` distribution
- Pytest fixture vault + 7 detector tests
