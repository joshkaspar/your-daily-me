# Agent Operating Contract — Your Daily Me

This repository is designed to be customized and extended by AI coding agents on behalf of humans.
**Agents manage the code; humans manage the decisions.**

## Repository Map

- `core/` — Stable orchestration engine (`run.py`, `check.py`, `render.py`, `config.py`, `validate.py`).
- `segments/` — Self-contained show modules (each has `manifest.yaml`, `brief.md`, `example_config.yaml`, and optional `fetch.py` / `check.py` / `after.py`). Read `segments/AGENTS.md` before adding or editing a segment.
- `adapters/` — Self-contained infrastructure plugins grouped by role (`writer/`, `voice/`, `publish/`, `schedule/`). Read `adapters/AGENTS.md` before adding or editing an adapter.
- `my/` — The user's personal show configuration, watchlist, sayings, and episode scripts.
- `my.example/` — Generic starter template copied to `my/` during setup.
- `docs/` — Human-facing guides (setup, how it works, configuration, commands, troubleshooting) and the voice audition page.
- `icons/` — The procedural cover-art generator and palettes.
- `.agents/skills/` — User-invoked agent skills (`setup`, `contribute`, `update`, `audit`).

## Validation Commands

Always run before opening a PR or finishing a change:

```bash
python3 core/validate.py
python3 core/run.py --config my.example/show.yaml --dry-run
```

## Prohibitions (Never-List)

1. **Never modify `core/` when adding a new segment or adapter.** If a new feature genuinely requires a core change, open an issue first rather than bundling core edits into a plugin PR.
2. **Never commit personal files (`my/`) in an upstream PR.** Keep personal configs, watchlists, locations, and episodes in the user's own fork.
3. **Never hardcode personal paths (`/home/...`, `/Users/...`), API keys, or personal locations** inside `segments/` or `adapters/`. Always accept configuration via `my/show.yaml` and secrets via environment variables.
4. **Never add heavy third-party dependencies** unless strictly necessary — prefer Python stdlib and `ffmpeg`. `core/validate.py` enforces this: any non-stdlib import must be listed in the manifest's `allowed_imports`.
5. **Never publish human-facing documentation without maintainer review.** Any documentation intended for humans (`README.md`, adapter setup guides, user-facing docs) must be reviewed by the maintainer before going public.

## Code Standards (Minimal & High-Signal)

Write boring, flat, minimal-diff code. Optimize for deletion and clarity over extensibility.

- **Flat over abstract:** Prefer direct procedural code over classes, factories, or single-use helpers. Duplicate 10 lines rather than inventing an abstraction.
- **Fail fast:** Never swallow exceptions (`except Exception: pass`) or silently fall back to mock/empty data. Raise a clear error and exit non-zero on missing config or failed I/O.
- **Zero narration:** Omit comments that describe *what* the code does. Only comment *why* when a constraint or workaround is non-obvious.
- **Strict scope:** Touch only the files required for the task. Do not reformat, rename, or refactor unrelated code.
