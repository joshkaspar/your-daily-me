---
name: setup
description: Interview a new user and generate their personal my/ show config, watchlist, sayings, podcast cover, and schedule workflow.
disable-model-invocation: true
---

# Set Up Your Daily Me

Complete the **discovery interview** before creating or editing any files.

## Steps

1. **Discover available options (dynamic catalog)**
   - Read `segments/*/manifest.yaml`, `adapters/*/*/manifest.yaml`, `my.example/show.yaml`, and `PALETTES` in `icons/ydm_icon.py`.
   - Never hardcode lists; present only segments, adapters, and palettes currently in the repo.

2. **Run the discovery interview (2–3 short rounds)**
   Follow the question batches in [reference.md](reference.md):
   - **Round 1 (Show & segments):** show name, listener name, episode length (brief / standard / deep), which segments to include, and location/units if `weather` is enabled.
   - **Round 2 (Content & taste):** news beats/RSS feeds (if `news`), favorite games/books/shows/artists (if `watchlist`), custom quotes or starter packs (if `sayings`), and optional custom opening/sign-off.
   - **Round 3 (Infra & cover):** writer LLM + voice adapter + publish/schedule adapter (default: `cloud-api` + `phonon-31m` `Juniper` + `gh-pages-rss` + `github-actions`), plus icon palette from `PALETTES` (default: `dawn`).
   - Confirm a concise summary of choices with the user before writing files.

3. **Generate `my/` files & personalized cover**
   - Write `my/show.yaml` (starting from `my.example/show.yaml` structure, adjusting `show.words` to match chosen length and segments).
   - Write `my/watchlist.md` (if `watchlist` enabled) and `my/sayings.md` (if `sayings` enabled).
   - Generate `my/cover.png` using `icons/ydm_icon.py` with the user's chosen palette and exact segment list + word midpoints (see [reference.md](reference.md)).
   - If using `github-actions`, copy `adapters/schedule/github-actions/daily.yml` to `.github/workflows/daily.yml` and adjust the cron time to the user's timezone.

4. **Dry-run verification & handoff**
   - Run `python3 core/validate.py` and `python3 core/run.py --config my/show.yaml --dry-run`.
   - Give the user the exact next steps for secrets, GitHub Pages, and subscribing to `feed.xml` (see [reference.md](reference.md)).

## Reference

- Interview guide, cover command & handoff checklist: [reference.md](reference.md)
- Repo contract: [AGENTS.md](../../../AGENTS.md)
