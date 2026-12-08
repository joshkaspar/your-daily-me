---
name: contribute
description: Package a new or improved segment, adapter, or icon palette from a personal fork into a clean, contract-compliant upstream PR for Your Daily Me without leaking personal config or touching core/.
---

# Contribute to Your Daily Me

Use this skill when the user wants to share a new segment (`segments/<name>/`), adapter (`adapters/<role>/<name>/`), or icon palette (`icons/ydm_icon.py`) back to the upstream repository.

## 1. Identify Scope & Enforce the Never-List

Read `AGENTS.md` first, plus either `segments/AGENTS.md` (for segments) or `adapters/AGENTS.md` (for adapters).

Check these hard rules before staging anything:
- **No `core/` edits** in a segment or adapter PR. If a feature genuinely needs a core change, tell the user to open an issue first instead of bundling it.
- **No personal files:** never commit anything under `my/`, `.env`, or `.github/workflows/daily.yml`.
- **No personal leaks:** strip hardcoded paths (`/home/...`, `/Users/...`), API keys, tokens, emails, personal locations, and personal names. Everything user-specific must come from `my/show.yaml` (`config:`) or environment variables.
- **Minimal dependencies:** prefer Python 3.12 stdlib and `ffmpeg`. If a third-party package is unavoidable, document it clearly in the adapter/segment manifest and README.

## 2. Verify Contract Conformance

### If contributing a Segment (`segments/<name>/`)
- Required files: `manifest.yaml`, `brief.md`, `example_config.yaml`.
- Optional hooks: `fetch.py`, `check.py`, `after.py` (JSON over stdin/stdout).
- `brief.md` rules:
  - Scripts are read aloud verbatim: no digits, symbols, URLs, or markdown.
  - Keep it **composable**: don't hardcode assumptions about being first/last or about specific sibling segments existing.
  - Note graceful omission if data is unavailable (especially when `optional: true`).
- `fetch.py` must handle network/API errors gracefully (log to `stderr`, return fallback `prompt_data` JSON, don't crash the pipeline).

### If contributing an Adapter (`adapters/<role>/<name>/`)
- Valid roles: `writer`, `voice`, `publish`, `schedule`.
- Required files: `manifest.yaml`, `example_config.yaml`, and the role entrypoint (`write.py`, `synthesize.py`, `publish.py`, or `README.md` for `schedule`).
- Document hardware/cost expectations in `manifest.yaml` (`hardware:`) and required secrets in `env_vars:`.

### If contributing an Icon Palette (`icons/ydm_icon.py`)
- Follow the palette import rules in `icons/README.md` (signature accent in slot 0, contrast >= 3:1 against `bg` and `tile`, CIE76 ΔE >= 15 between all pairs, `sun` brightest).
- Verify with `python3 icons/ydm_icon.py report --palette <name> --modules news:400,weather:160,almanac:300,watchlist:220,sayings:120` (must exit 0 with `checks: all pass`).

## 3. Create a Clean PR Branch

Personal forks often have commits touching `my/` or `.github/workflows/daily.yml` on `main`. Do **not** open a PR from a branch that includes personal commits.

1. Ensure `upstream` remote points to the upstream repo (if missing, check `gh repo view --json parent` or ask the user).
2. `git fetch upstream`
3. Create a clean branch off `upstream/main`:
   ```bash
   git checkout -b contrib/<name> upstream/main
   ```
4. Copy or cherry-pick **only** the contributed files (e.g. `segments/<name>/` or `adapters/<role>/<name>/`) onto `contrib/<name>`.

## 4. Validate & Regenerate Catalog

Run both validation commands and fix any errors before committing:

```bash
python3 core/validate.py --update-catalog
python3 core/run.py --config my.example/show.yaml --dry-run
```

- Test any new `fetch.py`, `check.py`, or adapter entrypoint directly with sample JSON on stdin to confirm it runs cleanly.
- Review `git status` and `git diff --stat` to confirm **zero** personal files and **zero** `core/` changes are included.

## 5. Commit & Open the PR

1. Commit the contributed files + the updated catalog in `README.md`.
2. Push the branch to the user's fork (`git push -u origin contrib/<name>`).
3. If `gh` CLI is authenticated, offer to open the PR with `gh pr create`; otherwise give the user the PR URL, title, and a short description covering:
   - What the segment/adapter/palette does
   - Hardware/API/cost notes (if any)
   - Validation & test results
