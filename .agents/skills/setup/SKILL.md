---
name: setup
description: Interview a new user (voice samples first, then segments, icon palette, and optional tweaks) and generate their personal my/ show config, cover, and workflow.
disable-model-invocation: true
---

# Set Up Your Daily Me

Complete the **discovery interview** before creating or editing any files.

## Steps

1. **Discover available options (dynamic catalog)**
   - Read `segments/*/manifest.yaml`, `adapters/*/*/manifest.yaml`, `my.example/show.yaml`, and `PALETTES` in `icons/ydm_icon.py`.
   - Never hardcode lists; present only segments, adapters, and palettes currently in the repo.

2. **Run the discovery interview (in order)**
   Follow the batches in [reference.md](reference.md):
   - **Step A — Target setup, local models & voice first:** Ask what hardware they have (zero-hardware GitHub Actions vs. always-on Mac/Linux/GPU/Pi) and **actively consider local models** (local LLM via Ollama/`mlx_lm`/`llama.cpp` + local voice) if their machine can run them. Nudge them to **listen to the voice samples** for their target setup before choosing (play locally if supported, or link them to the voice samples in the repo/README). Lock in voice, writer, publish, and schedule adapters so any required API keys are clear upfront.
   - **Step B — Target length, segments & personal content:** Ask for their **target episode length** (brief ~5–6 min, standard ~8–10 min, deep ~12–15 min, or custom minutes), pick which segments to include, and gather `watchlist` items (plus `news` beats/feeds, `weather` city/units, and `sayings` packs/quotes). Check the **free-tier budget** in [reference.md](reference.md) and warn the user if their target length exceeds their chosen API or runner's predicted free limit.
   - **Step C — Procedural cover & palette:** Explain that their show icon/cover is **procedurally generated** from their chosen segments (one wave per segment, sized by runtime), and ask if they want to keep `dawn` or pick another palette from `PALETTES` (point them to `icons/preview/terminal-palettes.png`).
   - **Step D — Optional tweaks or dry-run:** Ask if they want to customize show name, listener name, or opening/sign-off, or jump straight to generating files and running a dry-run.

3. **Generate `my/` files & personalized cover**
   - Write `my/show.yaml` (adjusting `show.words` to match chosen length and segments).
   - Write `my/watchlist.md` (if `watchlist` enabled) and `my/sayings.md` (if `sayings` enabled).
   - Generate `my/cover.png` via `icons/ydm_icon.py` with their chosen palette and segment word midpoints (see [reference.md](reference.md)).
   - If using `github-actions`, copy `adapters/schedule/github-actions/daily.yml` to `.github/workflows/daily.yml` and set the cron time for their timezone.

4. **Dry-run verification & handoff**
   - Run `python3 core/validate.py` and `python3 core/run.py --config my/show.yaml --dry-run` (in network-isolated web sandboxes like Codex Web, verify offline with `python3 core/validate.py` and `load_show_config('my/show.yaml')` instead).
   - Share the exact next steps for merging/committing to their fork, adding secrets, enabling GitHub Pages, and subscribing to `feed.xml` (see [reference.md](reference.md)).

## Reference

- Interview details, cover command & handoff checklist: [reference.md](reference.md)
- Repo contract: [AGENTS.md](../../../AGENTS.md)
