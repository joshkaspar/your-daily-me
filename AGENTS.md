# Agent Operating Contract — Your Daily Me

This repository is designed to be customized and extended by AI coding agents on behalf of humans.
**Agents manage the code; humans manage the decisions.**

## Repository Map

- `core/` — Stable orchestration engine (`run.py`, `check.py`, `render.py`, `config.py`, `validate.py`).
- `segments/` — Self-contained show modules (each has `manifest.yaml`, `brief.md`, `example_config.yaml`, and optional `fetch.py` / `check.py` / `after.py`). Read `segments/AGENTS.md` before adding or editing a segment.
- `adapters/` — Self-contained infrastructure plugins grouped by role (`writer/`, `voice/`, `publish/`, `schedule/`). Read `adapters/AGENTS.md` before adding or editing an adapter.
- `my/` — The user's personal show configuration, watchlist, sayings, and episode scripts.
- `my.example/` — Generic starter template copied to `my/` during setup.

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
4. **Never add heavy third-party dependencies** unless strictly necessary — prefer Python stdlib and `ffmpeg`.
