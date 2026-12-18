# Doc plan

Phase: Surface (row 3 of 15)

## Decisions

- **Project type:** web or self-hosted app (open source, heading for a public launch)
- **Size tier:** standard
- **Audience:** the README, `docs/` and adapter READMEs are for the project's users: non-technical people who set up and change their show by asking a coding agent. The README's contributing section is for contributors.
- **Scope:** the README, `docs/*.md`, adapter READMEs (`adapters/*/*/README.md`) and `icons/README.md`. `docs/index.html` (voice samples page) is checked for drift only, and the README keeps linking to it as the main place to audition voices. `AGENTS.md` files and `.agents/skills/` are checked against the code but not rewritten.
- **README length cap:** about 100 lines, not counting the generated catalog tables between `<!-- CATALOG:START -->` and `<!-- CATALOG:END -->`
- **README constraint:** `core/validate.py --update-catalog` rewrites the README between the catalog markers; keep both markers intact.
- **One-liner:** It sets up a personalized daily podcast that writes and voices a fresh episode every morning from the news feeds and topics you pick, and it can run for free in the cloud or on your own computer.
- **Assumed knowledge:** nothing technical. The reader should know that starting costs no money and no hardware, and that changes are meant to be made by asking a coding agent.
- **Wrong uses:** not a podcast client or player: it doesn't find or play existing shows or audio. It writes and voices a brand-new episode from text each day.
- **Code changes:** frozen on this branch (`docs/interview`, created from `bugs-and-features` at `b2c27d4`)
- **README front door (README phase):** opening uses the one-liner; privacy warning right after the badges; status line with why the project exists; guides line under *How it works*; *Getting help* section before the license. 97 lines outside the catalog.
- **Help channel:** GitHub Issues for bugs and questions alike; no separate place for questions yet.
- **Code issues:** drafted here, under *Code issues*; the maintainer moves any they want to `TODO.md`.

## Coverage table

| # | Surface | Source pointer | Target doc | Status | Trigger used |
|---|---|---|---|---|---|
| 1 | Setup and installation | `.agents/skills/setup/`, `my.example/`, `requirements.txt`, `adapters/schedule/github-actions/` | README quick start, `docs/setup.md` | covered – verified | last fresh setup |
| 2 | How an episode gets made | `core/run.py` | `docs/how-it-works.md` | covered – verified | none |
| 3 | Show configuration (`show.yaml`) | `core/config.py`, `my.example/show.yaml` | `docs/configuration.md` | covered – unverified | none |
| 4 | Environment variables | `os.environ` reads in `core/`, `segments/`, `adapters/` (incl. lookup table at `adapters/writer/cloud-api/write.py:243`) | `docs/configuration.md` (environment section) | covered – unverified | none |
| 5 | Commands and flags | argparse in `core/run.py`, `core/check.py`, `core/render.py`, `core/validate.py` | `docs/commands.md` | covered – unverified | none |
| 6 | Script checks and the rewrite loop | `core/check.py`, `segments/*/check.py` | `docs/how-it-works.md` (step 3) | covered – unverified | none |
| 7 | Segments and their options | `segments/*/manifest.yaml`, `segments/*/example_config.yaml`, `segments/*/fetch.py` | `docs/configuration.md`, README catalog | covered – unverified | none |
| 8 | Writer | `adapters/writer/cloud-api/` | `adapters/writer/cloud-api/README.md` | covered – unverified | none |
| 9 | Voices and mastering | `core/render.py`, `adapters/voice/*` | voice adapter READMEs, `docs/how-it-works.md` (step 5), `docs/index.html` (drift only) | covered – unverified | none |
| 10 | Publishing and privacy | `adapters/publish/gh-pages-rss/` | `adapters/publish/gh-pages-rss/README.md` | covered – unverified | none |
| 11 | Daily schedule | `adapters/schedule/github-actions/` | `adapters/schedule/github-actions/README.md` | covered – unverified | none |
| 12 | Cover art | `icons/ydm_icon.py`, `icons/build_set.py` | `icons/README.md` (user sections; banner and project icon set left out) | covered – unverified | none |
| 13 | Built-in agent skills | `.agents/skills/*/SKILL.md` | README (agent skills section) | covered – unverified | none |
| 14 | Troubleshooting | errors raised in `core/` and adapters | `docs/troubleshooting.md` | covered – unverified | none |
| 15 | Contributing | `AGENTS.md`, `segments/AGENTS.md`, `adapters/AGENTS.md`, `core/validate.py`, `.github/workflows/validate.yml` | README (contributing section) | covered – unverified | none |

Left out: banner and project-icon build steps in `icons/README.md` (maintainer-only); `docs/assets/` generator scripts.

## Unknowns

- Does choosing `gh-pages` in Settings → Pages before the first workflow run fail on a fresh fork? (row 1): the maintainer has never run the cloud path from a fresh fork; docs now run the workflow first, so either way the steps work.
- Does a fresh fork need Actions enabled in its Actions tab before `daily.yml` (manual or scheduled) runs? (row 1): nobody has set it up from a fresh fork; not written as a step until confirmed.
- Does the cloud path work end to end from a fresh fork at all? (row 1): it has never been tried; only the local path has been tried from a fresh clone.

## Contextual answers

- One-liner, assumed knowledge and wrong uses as recorded under *Decisions* (Plan phase; role: maintainer)
- Nobody, the maintainer included, has set the show up from a fresh fork (row 1; role: maintainer)
- Two small models followed `docs/setup.md`'s local path in fresh clones; they tripped on Ubuntu 24.04 needing `python3.12-venv` before `python3 -m venv` works, and on the truncated dry-run output. Both are covered in `docs/setup.md` (row 1, event: fresh-clone test runs; role: maintainer)
- The maintainer has run the project only on Python 3.12; on 2026-12-16 a test run of `validate.py` plus `--dry-run` passed on Python 3.14.9, and rendering was never tried there (row 1, `docs/setup.md:15`; role: maintainer)
- Smoke test 2026-12-18: fresh clone of `docs/interview` at `b2c27d4`, Python 3.12.3, venv made with `uv` (this machine lacks `python3.12-venv`, and `python3 -m venv` failed with the documented `ensurepip` error). `validate.py` printed `Validation OK: 5 segment(s), 9 adapter(s).`; the dry run fetched all five segments with no warnings and exited 0 (row 1; run by claude)

- Status: active; maintained by one person, who runs it every day for their own show (README phase; role: maintainer)
- Why it exists: it started as an AI-written two-host deep dive that never felt real enough; reused as a short daily newscast it worked so well the maintainer forgot it was AI-generated, so they made it something anyone can set up (README phase; role: maintainer)

- Intended fetch behaviour: one stuck feed shouldn't kill the whole episode; a fetch that times out should get the same `(data unavailable today)` treatment as a crash (row 2, `core/run.py:85-91`; role: maintainer)
- Passing a fetch's invalid JSON to the writer was never deliberate; treating it like a crash would make more sense (row 2, `core/run.py:99-103`; role: maintainer)

## Promotion candidates

## Planned visuals

- Proof that the show is real: a screenshot of a Your Daily Me feed in a podcast app, or a short sample-episode clip (README, right after the opening paragraph or beside *Choosing a voice and writer*): alt text "A podcast app showing a Your Daily Me feed with a week of daily episodes"; deferred 2026-12-18 at /doc-polish: the maintainer will pick an episode free of personal details for a 45 to 60 second clip (preferred over a screenshot), linked right after the README's opening paragraph. Until then, the voice-samples link stands in.

## Companion files

- `CONTRIBUTING.md` (missing): would hold the exact local commands a contributor runs before a PR (`python3 core/validate.py --update-catalog`, `ruff check core/ segments/ adapters/`, `ruff format --check core/ segments/ adapters/`, `pyright`, the dry run) and the `core-approved` rule; local setup is the barrier newcomers report most. Suggested; the maintainer's decision.
- `.github/ISSUE_TEMPLATE/` (missing): a YAML bug-report form asking for the setup path (cloud or local), Python version, the adapters in `my/show.yaml` and the run log; questions also go to Issues for now, so no `config.yml` redirect to Discussions yet. Suggested; the maintainer's decision.
- `.github/PULL_REQUEST_TEMPLATE.md` (present, short): already asks for summary, real output, failure behaviour and human sign-off; no change suggested.

## Hazards

- A full local run without `--skip-publish` force-pushes a one-commit `gh-pages` branch to the `origin` remote, replacing its history; in a plain clone of upstream that is the upstream project, and the feed is public on free GitHub (`adapters/publish/gh-pages-rss/publish.py:198-214`): warning in `docs/setup.md` at the full-episode step, which now shows `--skip-publish`.

## Code issues

- Fetch timeout stops the whole run: `subprocess.run(..., timeout=120)` raises `TimeoutExpired`, which nothing catches, so one hanging feed means no episode that day. The maintainer intends a timeout to be treated like a failed fetch (`WARNING:` plus `(data unavailable today)`) (`core/run.py:85-91`): drafted here. Docs describe current behaviour; update `docs/how-it-works.md` (Fetch table) and `docs/setup.md` (check section) when fixed.
- Invalid JSON from a fetch is passed raw to the writer as the segment's material, instead of being treated like a failed fetch; the maintainer says this was not deliberate (`core/run.py:99-103`): drafted here. Docs describe current behaviour; update the Fetch table in `docs/how-it-works.md` when fixed.

## Drift found

- README quick start and `docs/setup.md` had Settings → Pages (`gh-pages`) before the first workflow run vs `gh-pages` created by the first publish at `adapters/publish/gh-pages-rss/publish.py:212`: fixed in both docs (run first, then Pages).
- `.agents/skills/setup/reference.md:72-73` handoff checklist has the same Pages-before-first-run order: out of scope for rewrites; for the maintainer to fix.
- `docs/how-it-works.md:24` said a fetch taking more than 2 minutes lets the episode go ahead vs `core/run.py:90` (uncaught timeout stops the run): docs fixed to current behaviour; logged as a code issue (the maintainer intends the documented behaviour).
- Note for row 4: `adapters/schedule/github-actions/daily.yml:53-61` passes only API keys and `GITHUB_TOKEN`; `LLM_BASE_URL`, `TTS_BASE_URL`, `WHISPER_URL` and `MUSIC` set as Actions secrets never reach the run (they work from `show.yaml` instead). Check the docs against this in row 4.
