---
name: update
description: Pull upstream changes for Your Daily Me, summarize newly contributed segments, adapters, and icon palettes, and verify the user's local show config still validates cleanly.
---

# Update Your Daily Me from Upstream

Use this skill when the user wants to pull the latest upstream improvements and see what new segments, adapters, or palettes have been added by the community.

## 1. Check Working Tree & Remotes

1. Run `git status -sb`. If the user has uncommitted edits, warn them and either commit their local changes or stash them before merging.
2. Check `git remote -v` for an `upstream` remote:
   - If `upstream` does not exist, check `gh repo view --json parent -q .parent.url` (if `gh` is available) or ask the user for the upstream repo URL, then run `git remote add upstream <url>`.
3. Fetch upstream:
   ```bash
   git fetch upstream
   ```

## 2. Preview What's New Before Merging

Compare `HEAD..upstream/main`:

```bash
git log --oneline HEAD..upstream/main
git diff --name-status HEAD..upstream/main
```

If `HEAD` is already up to date with `upstream/main`, tell the user and stop.

Otherwise, inspect the diff and summarize what's new in plain language:
- **New or updated segments:** read `manifest.yaml` for any added/changed folders under `segments/` (name, description, default word range, optionality).
- **New or updated adapters:** read `manifest.yaml` for any added/changed folders under `adapters/` (role, name, description, hardware/cost notes).
- **Icon palettes & branding:** note any new presets added to `PALETTES` in `icons/ydm_icon.py`.
- **Core / skills updates:** brief one-line summary of any changes in `core/` or `.agents/skills/`.

## 3. Merge Upstream Cleanly

Merge `upstream/main` into the user's current branch:

```bash
git merge upstream/main
```

- Personal files live in `my/`, which upstream never modifies.
- If a merge conflict happens in `README.md` (catalog table), accept upstream's version or re-run `python3 core/validate.py --update-catalog` after resolving.
- Never overwrite or discard the user's `my/` config, `my/watchlist.md`, `my/sayings.md`, or `my/episodes/`.

## 4. Validate the User's Show

Run validation and a dry run against the user's config (falling back to `my.example/show.yaml` if `my/show.yaml` doesn't exist yet):

```bash
python3 core/validate.py
python3 core/run.py --config my/show.yaml --dry-run
```

Report any validation issues or config deprecations immediately.

## 5. Offer Next Steps

Present the summary of newly available segments, adapters, and palettes, and ask if the user would like to enable any of them in `my/show.yaml` (or regenerate their show cover with a new palette).
