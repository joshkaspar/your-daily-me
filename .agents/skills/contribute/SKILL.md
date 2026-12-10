---
name: contribute
description: Package a segment, adapter, or icon palette onto a clean-room branch and open an upstream PR.
disable-model-invocation: true
---

# Contribute to Your Daily Me

## Steps

1. **Confirm target, check duplicates & contract conformance**
   - Check open upstream PRs/issues (`gh pr list --repo <upstream> --state open`, `gh issue list --repo <upstream> --state open`) and warn the user if an overlapping PR already exists.
   - Read `AGENTS.md` (Never-List), plus the matching **external reference** below.
   - Run a **personal-data scrub** on the target files: strip personal paths, secrets, locations, and personal names; move user config to `show.yaml` / env vars.

2. **Create a clean-room branch**
   - Ensure `upstream` remote exists (`gh repo view --json parent` or ask).
   - `git fetch upstream && git checkout -b contrib/<name> upstream/main`
   - Copy or cherry-pick **only** the contributed files (never `my/`, `.env`, `.github/workflows/daily.yml`, or `core/`).

3. **Validate & catalog sync**
   - Run `python3 core/validate.py --update-catalog` and `python3 core/run.py --config my.example/show.yaml --dry-run`.
   - Smoke-test any new `fetch.py` / `check.py` / adapter entrypoint with sample stdin JSON (or `icons/ydm_icon.py report` for palettes).
   - Inspect `git diff --stat` to verify zero personal leaks and zero `core/` edits.

4. **Publish PR**
   - Commit the contribution + updated `README.md` catalog, push `contrib/<name>` to `origin`, and open a PR (`gh pr create` or share the PR link + summary with hardware/cost notes).

## Reference

- Segment contract: [segments/AGENTS.md](../../../segments/AGENTS.md)
- Adapter contract: [adapters/AGENTS.md](../../../adapters/AGENTS.md)
- Icon palette rules: [icons/README.md](../../../icons/README.md)
