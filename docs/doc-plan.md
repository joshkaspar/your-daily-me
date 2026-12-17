# Doc plan

Phase: Surface (row 5 of 15)

## Decisions

- **Audience:** `README.md` is for someone deciding whether to try this, who may never open a terminal. `docs/` is for users customizing their show, mostly through their coding agent. `AGENTS.md`, `segments/AGENTS.md` and `adapters/AGENTS.md` are for coding agents and contributors.
- **Scope:** `README.md`; new `docs/setup.md`, `docs/how-it-works.md`, `docs/configuration.md`, `docs/commands.md`, `docs/troubleshooting.md`; new READMEs for `adapters/writer/cloud-api`, `adapters/publish/gh-pages-rss`, `adapters/voice/kokoro-onnx`, `adapters/voice/openai-tts`; drift checks on the existing adapter READMEs, the AGENTS.md contracts, `icons/README.md` and `docs/index.html`. Every doc for people gets the maintainer's review before it goes public (`AGENTS.md` rule 5).
- **README length cap:** about 100 lines, not counting the generated catalog tables between `<!-- CATALOG:START -->` and `<!-- CATALOG:END -->`.
- **One-liner:** "This repo allows a user to setup a personalized, fully autonomous daily podcast, with source checking and quality control that can run for free in the cloud or on their own hardware." (Corrected in this session: "source checking" here means the writer must ground stories in the chosen feeds and name each story's source, with an automatic check on attribution, not web-search fact verification. See Contextual answers.)
- **Assumed knowledge:** customization is meant to go through a coding agent, including adding new segments and adapters. Starting costs no hardware and no money.
- **Wrong uses:** it is not a podcast client or player. It does not find existing audio; it writes and voices a new episode from text every day. The README says so in one plain line near the top.
- **Left out:** `TODO.md` (backlog), `.agents/skills/*` (instructions for agents), `.github/PULL_REQUEST_TEMPLATE.md`. Documented only where another doc links to them.
- **README choices (2026-12-16):** README links `docs/how-it-works.md` since row 3 was written.
- **README choices, first pass (2026-12-16):** short cloud quick start plus check commands, local path handed off to `docs/setup.md`; no prices in README (voices grouped as free local, no-card cloud, billing-account cloud); two badges (CI, license); one-paragraph how-it-works with no link until `docs/how-it-works.md` exists; palette list moved to `icons/README.md`; keep the github.io samples link.
- **Plan file location:** kept at `docs/doc-plan.md`. If GitHub Pages is served from `main` → `/docs`, this file becomes public; the maintainer will add a `_config.yml` exclude themselves.

## Coverage table

| # | Surface | Source pointer | Target doc | Status | Trigger used |
|---|---|---|---|---|---|
| 1 | Setup and installation: the no-terminal cloud path and the local path, with Python 3.12, ffmpeg and optional voice packages | `README.md` Quick Start, `requirements.txt`, `pyproject.toml`, `adapters/schedule/github-actions/daily.yml`, `.agents/skills/setup/` | `README.md` (short) + `docs/setup.md` | covered – verified (local path, 2026-12-16; cloud path unverified); README quick start written 2026-12-16 | setup host-state questions |
| 2 | What it is, and what it isn't (not a podcast player) | interviewee answers, `core/run.py` | `README.md` | covered – verified (README written 2026-12-16) | one-liner; wrong-use inversion |
| 3 | How an episode gets made: fetch, write, check, voice, master, publish | `core/run.py`, `core/render.py` | `docs/how-it-works.md` | covered – verified (2026-12-16) | naive-reader playback (`max_passes`) |
| 4 | Quality control: script checks, rewrite passes, source attribution, optional audio drift check | `core/check.py`, `segments/*/check.py`, `segments/news/brief.md`, `core/render.py:214` | `docs/how-it-works.md` | covered – verified (2026-12-16) | naive-reader playback (news source list) |
| 5 | Show settings in `my/show.yaml` | `core/config.py`, `my.example/show.yaml`, each `example_config.yaml` | `docs/configuration.md` | to be written | none |
| 6 | Environment variables and secrets the code reads | `os.environ` reads in `core/`, `segments/`, `adapters/` | `docs/configuration.md` | to be written | none |
| 7 | Choosing a writer: cloud APIs or a local LLM server | `adapters/writer/cloud-api/` | `adapters/writer/cloud-api/README.md` | to be written | none |
| 8 | Choosing a voice and what it costs | `adapters/voice/*`, `docs/index.html` | `docs/index.html` (main audition page, linked from README) + README section + per-voice READMEs (new for kokoro-onnx, openai-tts) | covered – verified (README section rewritten 2026-12-16 without prices; per-voice READMEs for kokoro-onnx, openai-tts still to write) | none |
| 9 | Publishing, the feed, and privacy | `adapters/publish/gh-pages-rss/` | `adapters/publish/gh-pages-rss/README.md` | to be written | none |
| 10 | Running on a schedule | `adapters/schedule/github-actions/` | `adapters/schedule/github-actions/README.md` | covered – unverified | none |
| 11 | Commands and flags: `run.py --dry-run`/`--skip-*`, `check.py`, `render.py`, `validate.py` | argparse blocks in `core/run.py:296`, `core/check.py:183`, `core/render.py:404`, `core/validate.py:328` | `docs/commands.md` | to be written | none |
| 12 | Troubleshooting, built from the errors the code raises | `raise` / `SystemExit` sites in `core/`, `segments/`, `adapters/` | `docs/troubleshooting.md` | to be written | none |
| 13 | Agent skills: setup, update, contribute, audit | `.agents/skills/` | `README.md` section | covered – verified (README 2026-12-16) | none |
| 14 | Adding segments and adapters: contracts, validator, CI path protection, `core-approved` label | `segments/AGENTS.md`, `adapters/AGENTS.md`, `core/validate.py`, `.github/workflows/validate.yml` | existing AGENTS.md files + `README.md` section | README section verified 2026-12-16; AGENTS.md drift check still to do | none |
| 15 | Your show's cover art: procedural icon and palettes | `icons/ydm_icon.py` | `icons/README.md` (full doc), linked from `docs/configuration.md` and `README.md` | README link written 2026-12-16; `icons/README.md` drift check and `docs/configuration.md` link still to do | none |

## Unknowns

- Does a fresh fork set up cleanly by either path in `docs/setup.md`? (row 1): nobody has ever set it up from a fresh fork, the author included. Specifically unconfirmed: whether a new fork must first enable Actions (GitHub disables workflows in forks until the owner enables them; not stated in any doc yet, because no repo file or interviewee answer confirms it for this project).
- Does a full episode (render and voice) run on Python versions other than 3.12? (row 1): CI, `daily.yml:31` and `pyproject.toml` all use 3.12; nothing pins it locally; the author has never tried another version. On 2026-12-16 the local check (`validate.py` + `--dry-run`) passed on Python 3.14.9, with `ptts` installing cleanly; rendering was not run.
- Voice and writer prices (Deepgram credit, GCP free characters, per-day API costs) are in the generated catalog and adapter READMEs but nothing in the repo confirms them; README dropped them by decision 2026-12-16 (row 8). The catalog's figures come from each `manifest.yaml`.

## Contextual answers

- Hard-coded outlet list in `segments/news/check.py:10–14` flags correctly attributed stories from outlets not on it: author agreed it needs fixing; filed as issue #1 (row 4; role: author and owner).
- Whisper audio check (`core/render.py:290`): "TTS models hallucinate and make mistakes just like any other AI, this ensures that those mistakes don't make it to the podcast. There is also automated ffmpeg editing that needs to be checked." The author uses it on their own show because Whisper works well and can be co-loaded with their regular local models (row 4; role: author and owner).
- The author believed the Whisper check also covered the automated ffmpeg editing; shown `core/render.py:226–228` (check runs on the raw take; `_cut` and the trim/fade after it are not re-checked), they confirmed the code is right and they hadn't known. Doc states it as the code does (row 4; role: author and owner). Possible improvement, not filed: re-check the edited take.

- Raising `max_passes` (`core/run.py:331`) trades tokens and time; if episodes keep needing every pass, something needs fixing instead (row 3; role: author and owner).
- The `(data unavailable today)` path (`core/run.py:91–95`) has never fired in practice; segment fallback data (e.g. almanac's second source) has covered every failure so far (row 3; role: author and owner).

- One-liner and assumed knowledge as recorded under Decisions (Plan step 3; role: author and owner).
- If someone tried to use this as a traditional podcast client or player they'd be very frustrated: it does not find audio, it generates it from text (Plan step 4; role: author and owner).
- "Source checking" in the one-liner came from the author's personal version, which has web search and verifies sources. The public version grounds stories in the chosen feeds; on 2026-12-16 the author ported to it the corroboration and attribution rules in `segments/news/brief.md:10–12` and the `SOURCED_RE` attribution check in `segments/news/check.py:10` (commit `6af0898`; role: author and owner).
- `docs/index.html` exists because GitHub's README is a clunky way to audition and compare TTS voices; it is meant as the convenient place to listen (row 8; role: author and owner).
- `icons/README.md` explains how each show's icon is procedurally generated, and belongs in the docs (row 15; role: author and owner).

- Nobody, the author included, has ever set the project up from a fresh fork; the author has never run it on a Python version other than 3.12 (row 1, setup host-state questions; role: author and owner).

- Smoke test, 2026-12-16: a small local model (muse-glimmer, via Hermes) followed `docs/setup.md`'s local path in a fresh clone (`~/ydm-setup-test-glimmer`, branch `try-doc-interview` at `6af0898`) with a venv on Python 3.14.9. `validate.py` printed `Validation OK: 5 segment(s), 9 adapter(s).`; the dry run printed both headers and live feed items (checked independently from the clone and `/tmp/dryrun_output.txt`). Its six wording complaints were fixed in the doc: fork vs clone, Python version note, ffmpeg not needed for the check, editing `my/show.yaml` optional, `my.example` fallback wording, virtual environment step; plus a note that the dry-run output is truncated at 2,500 characters (`core/run.py` dry-run branch) (row 1; role: author and owner, who ran the test).

- Second smoke test, 2026-12-16: qwen4-35b-a3b (via pi) followed `docs/setup.md` in a fresh clone (`~/Projects/ydm-public-test/ydm-setup-test-qwen4`). Check passed on Python 3.12, also with `--config my.example/show.yaml` before `my/` existed. Fixed in the doc from its findings: stock Ubuntu 24.04 needs `python3.12-venv` before `python3 -m venv` works (confirmed on this machine: `ensurepip is not available`); truncation is 1,500 chars for the brief and 2,500 for the prompt (`core/run.py:324,326`), not 2,500 overall; explicit `cp -r my.example my`; the dry run creates empty `episodes/` and `state/` folders; the `Fetching segment` lines (row 1; role: author and owner, who ran the test).

## Promotion candidates

- `max_passes` guidance (row 3): written into `docs/how-it-works.md` step 3. Decided 2026-12-16: a code comment for the maintainer to add beside `max_passes` in `my.example/show.yaml` and `adapters/writer/cloud-api/example_config.yaml`, in the author's wording: `# Each pass is another writer call. If episodes regularly need all of them, tweak the check or figure out what is sending them back and fix that, rather than raising this much higher.`

## Drift found

- `segments/news/check.py:10–14` source detection depends on a hard-coded outlet list: issue #1 (https://github.com/joshkaspar/ydm-public/issues/1); documented as a limit in `docs/how-it-works.md`.

- README links the voice-samples page at https://joshkaspar.github.io/ydm-public/ vs GitHub Pages being off for the repo (`has_pages: false`; the URL returns "Site not found" on 2026-12-16), and the repo is private: logged for the maintainer, who will make the repo public and enable Pages from `main` → `/docs` (decided 2026-12-16; the README's CI badge also needs the repo public).
- `docs/setup.md` links to `docs/configuration.md`, which does not exist yet: resolved when row 5/6 is written.
- One-liner's "source checking" vs no automated fact verification in the code (`core/check.py`, `segments/news/check.py`): resolved; docs will describe grounding, attribution and the attribution check.
- `segments/news/brief.md:10` says to name the source "early in the story" vs `segments/news/check.py:39`, which accepts a source anywhere in the story: logged for the code (the check enforces presence, not position).
- README voice table says gemini-tts "auto-falls back to `phonon-31m`" vs `adapters/voice/gemini-tts/synthesize.py:117–120`, which falls back only when `fallback_adapter` is set (the example config sets it): fixed in README 2026-12-16.
- `segments/news/check.py` exit 1 means "fixable, still publishable" (`core/check.py:6–9`): docs must say the attribution check triggers a rewrite pass, not that it blocks an episode.
- `adapters/schedule/github-actions/README.md` step 2 and its `manifest.yaml` `env_vars` say to add `OPENAI_API_KEY` vs the example show using `provider: gemini` (`my.example/show.yaml`), which reads `GEMINI_API_KEY` (`adapters/writer/cloud-api/write.py:235–244`): to fix in docs (row 10; the manifest is code-adjacent, logged for the maintainer).
- README Option B (local path) omits `ffmpeg` (`core/render.py:60,360`) and the voice package (`ptts` / `kokoro-onnx`, `daily.yml:51–52`): fine for a dry run, the first real run fails. Fixed in `docs/setup.md` and README (2026-12-16).
- README says `core/validate.py` covers `ruff` and `pyright` vs `core/validate.py` running neither (CI runs them as separate steps, `.github/workflows/validate.yml`): fixed in README 2026-12-16.
- No doc says `--dry-run` needs network access vs `core/run.py:316` fetching every segment before the dry-run exit: fixed in `docs/setup.md`.
