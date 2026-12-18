# Segment Contract (`segments/<name>/`)

Each segment is a self-contained folder under `segments/<name>/`. Adding a segment must NOT require editing any file in `core/`.

## Required Files

1. **`manifest.yaml`**:
   ```yaml
   name: <folder-name>
   description: "One-line description shown in the README catalog."
   author: "@github-handle"
   default_words: [100, 250]
   optional: false              # true if the writer may omit the section when nothing qualifies
   merge_with_previous: false   # true to append to the previous section (separated by `...` instead of `===`)
   requires_web: true           # informational
   config_schema: {}            # document accepted keys under `config:`
   ```
2. **`brief.md`**: Concise writing instructions for the LLM (tone, structure, rules). Remember: scripts are read aloud verbatim, with no digits, symbols, URLs, or markdown.
3. **`example_config.yaml`**: Copy-pasteable snippet showing how to enable this segment in `my/show.yaml` (no secrets or personal data).

## Optional Hooks (Python 3.12, JSON over stdin/stdout)

- **`fetch.py`**: Deterministic data gathering before writing. Keep it short and flat: it pulls raw data and emits `prompt_data` and `meta`, nothing more. `core/validate.py` rejects a `fetch.py` over 200 lines. The line cap and the fixture requirement keep agent-written PRs small enough for a maintainer to review in minutes. The fixture also keeps CI offline and shows the next reader what the upstream payload looks like.
  - **stdin JSON**: `{"day": "YYYY-MM-DD", "config": {...}, "state_dir": "...", "my_dir": "...", "repo_root": "..."}`
  - **stdout JSON**: `{"prompt_data": "text included in the writer prompt", "meta": {...}}`
  - **Fail fast:** raise a clear error and exit non-zero on missing config or failed I/O; `core/run.py` handles episode-level degradation automatically.
  - **Deterministic fixture (`fixture.json`):** Every segment with a `fetch.py` must include a `fixture.json` in the same folder so `core/validate.py` can run its real parser offline:
    ```json
    {
      "stdin": {"day": "2026-07-20", "config": {...}},
      "upstream": {},
      "expect_contains": ["expected substring in prompt_data"]
    }
    ```
    - `core/validate.py` auto-injects `repo_root`, `my_dir` (`my.example/`), and a temporary `state_dir` into `stdin` when omitted (never hardcode local paths in `fixture.json`).
    - When `YDM_FIXTURE` is set in the environment, `fetch.py` must read `upstream` from that file instead of making network calls, and anchor any relative date/time cutoffs to `payload["day"]` (instead of `datetime.now()`) so fixtures stay deterministic forever.
    - `core/validate.py` verifies exit code `0`, valid JSON stdout with non-empty `prompt_data: str` and optional `meta: dict`, and all `expect_contains` substrings.
- **`check.py`**: Segment-specific script validation.
  - **stdin JSON**: `{"day", "episode_path", "text", "body", "sections", "config", "words", "merge_with_previous", "meta", "state_dir", "my_dir", "repo_root"}` (`merge_with_previous` is the resolved value: the show entry's setting, else the manifest's)
  - **stdout**: One problem description per line.
  - **exit code**: `0` = clean, `1` = fixable warning, `2` = fatal.
- **`after.py`**: Post-write state update. Runs once the writer passes end, unless the check is fatal (exit `2`), so it also runs when `check.py` left warnings (exit `1`). If it fails, `core/run.py` prints a warning and carries on.
  - **stdin JSON**: `{"day", "episode_path", "text", "config", "meta", "state_dir", "my_dir", "repo_root"}`

## What the validator enforces

- `manifest.yaml` has `name`, `description`, `author`, `default_words` (two integers) and `optional`. `name` matches the folder.
- `brief.md` and `example_config.yaml` exist.
- Every `.py` file compiles and imports only the standard library plus modules listed under `allowed_imports:` in `manifest.yaml`.
- No bare `# type: ignore`. Give an error code.
- No file in the folder contains a personal path (`/home/...`, `/Users/...`), a key-shaped string or an email address (other than `@users.noreply.github.com`).
- Any `fetch.py` has a `fixture.json` that runs offline under `YDM_FIXTURE`.

CI also runs `ruff check`, `ruff format --check` and `pyright`. `core/validate.py` does not.

## Time limits

Fetch 120 s, `check.py` 60 s, `after.py` 60 s, fixture run 15 s. A hook that runs over the limit fails.

## Before Opening a PR

Run `python3 core/validate.py` and confirm zero errors.
