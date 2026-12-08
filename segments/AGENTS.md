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

- **`fetch.py`**: Deterministic data gathering before writing.
  - **stdin JSON**: `{"day": "YYYY-MM-DD", "config": {...}, "state_dir": "...", "my_dir": "...", "repo_root": "..."}`
  - **stdout JSON**: `{"prompt_data": "text included in the writer prompt", "meta": {...}}`
  - **Fail fast:** raise a clear error and exit non-zero on missing config or failed I/O; `core/run.py` handles episode-level degradation automatically.
- **`check.py`**: Segment-specific script validation.
  - **stdin JSON**: `{"day", "episode_path", "text", "body", "sections", "config", "words", "meta", "state_dir", "my_dir", "repo_root"}`
  - **stdout**: One problem description per line.
  - **exit code**: `0` = clean, `1` = fixable warning, `2` = fatal.
- **`after.py`**: Post-write state update (runs only after `check.py` passes).
  - **stdin JSON**: `{"day", "episode_path", "text", "config", "meta", "state_dir", "my_dir", "repo_root"}`

## Before Opening a PR

Run `python3 core/validate.py` and confirm zero errors.
