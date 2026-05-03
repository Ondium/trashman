---
name: trashman
description: Audit a markdown vault for stale files, duplicates, value drift, and bloat. Emits a Claude-readable report and supports interactive cleanup. Trigger when user says "/trashman", "audit vault", "take out trash", "find duplicates", "clean up the vault".
allowed-tools: Read, Glob, Grep, Write, Bash
---

# trashman — Vault Hygiene Skill

You audit a markdown vault and surface findings. You never delete anything; the tool's `--apply` mode (v0.3.0+) handles deletes with explicit per-item user confirmation.

## Step 1 — Resolve vault root

Walk up from cwd until you find a directory containing `.trashman.toml`. That directory is the vault root. If not found, ask user: "No `.trashman.toml` found walking up from `<cwd>`. Run `--init` to create one?" — then stop.

## Step 2 — Locate the trashman script

The script is bundled with this plugin. Glob for it (forward-slash on all OSes):

```
~/.claude/plugins/cache/**/plugins/trashman/scripts/trashman.py
```

First match wins. Cache the absolute path for the conversation. If zero matches: tell the user "trashman plugin not installed correctly — try `/plugin install trashman@trashman` again." and stop.

## Step 3 — Check for fresh report

Read `<vault_root>/<output.report_path>` (default `<vault_root>/.trashman/report.md`; for Mike's vault, configurable to `system/context/trashman-report.md`). If `Generated:` timestamp is < 7 days old AND the user did not say "force" / "fresh" / "re-run", surface the existing report (jump to Step 5). Else continue to Step 4.

## Step 4 — Run audit

Run from the vault root:

```
python <script-path> --audit
```

Report exit code:
- 0 — "Vault clean — zero findings."
- 1 — continue (findings present)
- 2 — config error: surface stderr to user, stop
- 3 — IO error: surface stderr to user, stop

## Step 5 — Surface inline summary

Read the report file and show the user:
- Header line (date, files scanned, finding counts by severity)
- Top 3 findings per non-empty section
- Path to full report

## Step 6 — Offer next action

Ask: "Walk apply mode now (interactive cleanup, v0.3.0+), defer (report saved), or just acknowledge (close)?"

- **apply** (v0.3.0+ only — not yet shipped): run `python <script-path> --apply` and proxy y/n prompts through chat (one prompt per user turn). Confirm before each delete (HR 4 compliance).
- **defer**: confirm report path, end.
- **acknowledge**: end.

## Step 7 — Mike-vault hook (only if `system/context/findings-queue.md` exists)

After surfacing the report, edit `findings-queue.md` to remove any line containing `trashman_report_ready` so the next boot-summary doesn't re-flag it.

## Hard rules

- Never delete files yourself. Always go through `--apply`.
- Never edit user files. The tool's apply mode is the only writer.
- Never proceed without `.trashman.toml` — refusing to scan an unconfigured vault is correct.
- Never glob outside the vault root determined in Step 1.
