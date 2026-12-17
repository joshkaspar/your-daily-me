# Adapter Contract (`adapters/<role>/<name>/`)

Adapters plug infrastructure into `core/` without touching `core/`. Valid roles: `writer`, `voice`, `publish`, `schedule`.

## Required Files

1. **`manifest.yaml`**:
   ```yaml
   name: <folder-name>
   role: writer | voice | publish | schedule
   description: "One-line description shown in the README catalog."
   author: "@github-handle"
   hardware: "e.g. Mac mini 16GB / 8GB VRAM / Cloud API (~$0.10/day)"
   env_vars: []   # list of secret/env var names required
   ```
2. **`example_config.yaml`**: Copy-pasteable snippet for `my/show.yaml` (no secrets).
3. **Role entrypoint**:
   - **`writer/write.py`**: Reads JSON on stdin (`{brief, prompt, episode_path, pass_num, previous_script, problems, config}`) and writes the episode script to `episode_path`.
   - **`voice/synthesize.py`**: Reads JSON on stdin (`{text, voice, out_wav, config}`) and writes a WAV file to `out_wav` (`core/render.py` handles resampling, pauses, music, and MP3 encoding).
   - **`publish/publish.py`**: Reads JSON on stdin (`{show, episode, config, my_dir, repo_root}`) and publishes the MP3.
   - **`schedule/README.md`**: Setup guide + workflow/unit/plist template files.

## What the validator enforces

- `manifest.yaml` has `name`, `role`, `description` and `author`. `name` and `role` match the folder path. (`hardware` and `env_vars` are expected by this contract but not checked.)
- The role's entrypoint and `example_config.yaml` exist.
- Python files follow the same rules as segments: they compile, use only the standard library plus `allowed_imports:`, have no bare `# type: ignore`, and contain no personal paths, keys or emails.

CI also runs `ruff` and `pyright`.

## Time limits

Writer 900 s, voice synthesis 1800 s, publish 300 s.

## Before Opening a PR

Run `python3 core/validate.py` and confirm zero errors.
