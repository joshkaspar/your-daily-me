---
name: update
description: Pull upstream changes, summarize new segments/adapters/palettes, and validate the local show.
disable-model-invocation: true
---

# Update Your Daily Me

## Steps

1. **Prep remotes & working tree**
   - Check `git status -sb`; commit or stash dirty local edits first.
   - Ensure `upstream` remote exists (`gh repo view --json parent` or ask), then `git fetch upstream`.

2. **Upstream preview (before merging)**
   - Inspect `git log --oneline HEAD..upstream/main` and `git diff --name-status HEAD..upstream/main`.
   - Summarize newly added/changed **segments** (`segments/*/manifest.yaml`), **adapters** (`adapters/*/*/manifest.yaml`), **icon palettes** (`icons/ydm_icon.py`), and `core/` updates.

3. **`my/`-safe merge**
   - Run `git merge upstream/main` without modifying or overwriting `my/`.
   - If `README.md` catalog conflicts, resolve via `python3 core/validate.py --update-catalog`.

4. **Post-merge validation**
   - Run `python3 core/validate.py` and `python3 core/run.py --config my/show.yaml --dry-run` (fallback: `my.example/show.yaml`).
   - Offer to enable any newly added segments, adapters, or palettes in `my/show.yaml`.
