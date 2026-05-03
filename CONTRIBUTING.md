# Contributing to trashman

## Adding a detector

Each detector lives as a function in `plugins/trashman/scripts/trashman_lib/detectors.py` returning a `list[Finding]`. Wire it into `DETECTOR_REGISTRY` and document it in `docs/DETECTORS.md` (when present).

A detector contract:

```python
def detect_my_rule(records: list[FileRecord], cfg: TrashmanConfig) -> list[Finding]:
    ...
```

Each `Finding` has: `rule`, `severity` (`red` / `yellow` / `green`), `rel_path`, `detail` (one-line human-readable), `extra` (rule-specific dict).

## Tests

Add a fixture branch in `tests/conftest.py` and a `test_<rule>` in `tests/test_detectors.py`. Assert exact counts per severity. Mtimes must be set with `os.utime()` in fixture setup (committed mtimes drift on `git checkout`).

Run:

```
python -m pip install -e ".[dev]"
python -m pytest tests/ -v
```

## Encoding

All `open()` / `read_text()` / `write_text()` calls must pass `encoding="utf-8"`. Do not rely on the platform default (Windows defaults to cp1252 and silently corrupts non-ASCII characters).

## Commit messages

Conventional Commits (`feat:`, `fix:`, `chore:`, `docs:`, `test:`, `refactor:`).

## Pull requests

- One detector / fix per PR.
- New detector PRs include fixture + test.
- CI must be green before review.
