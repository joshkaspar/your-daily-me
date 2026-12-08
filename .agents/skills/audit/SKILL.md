---
name: audit
description: Run a read-only, subtraction-focused code quality audit on a single directory against AGENTS.md standards.
disable-model-invocation: true
---

# Audit Your Daily Me

Read-only pass. **Do not edit any files** until the user approves numbered items from the cut-list report.

## Steps

1. **Pick a single scope**
   - Ask the user which target to audit if not specified: `core/`, a single `segments/<name>/`, or a single `adapters/<role>/<name>/`.
   - Read `AGENTS.md` and the matching contract in **Reference**.

2. **Run mechanical checks first**
   - Run `ruff check <target>`, `pyright <target>` (via `uvx` if not on `PATH`), and `python3 core/validate.py`.
   - If `vulture` is available (`uvx vulture <target> --min-confidence 80`), run it to surface dead functions, variables, and imports.

3. **Manual subtraction pass**
   Inspect every file in `<target>` and flag only concrete violations:
   - **Dead code & unused config:** Unreferenced symbols, unused `manifest.yaml` / `example_config.yaml` keys, or leftover fields.
   - **Speculative abstractions:** Single-use helpers (unless needed to stay under `C901`), unnecessary classes/factories, or pass-through wrappers.
   - **Silent fallbacks:** `try/except` blocks that swallow errors, return dummy strings, or mask missing config instead of failing fast.
   - **Narrating comments:** Comments or docstrings restating *what* instead of *why*.
   - **Scope/size bloat:** `fetch.py` approaching the 200-line ceiling, or plugin logic that belongs in `core/`.

4. **Output a numbered cut-list report (read-only)**
   Group findings by file with exact `file:line` references:
   - **Safe deletions** (dead code, unused config keys, narrating comments)
   - **Flattening opportunities** (single-use helpers or abstractions to inline)
   - **Fail-fast fixes** (silent fallbacks to remove)
   - **Zero-change verdict:** If the target is clean, say so and propose nothing.

   Every item must shrink or clarify `<target>` — no new features, new abstractions, or style rewrites. Wait for the user to approve numbered items before editing.

## Reference

- Standards & Never-List: [AGENTS.md](../../../AGENTS.md)
- Segment contract: [segments/AGENTS.md](../../../segments/AGENTS.md)
- Adapter contract: [adapters/AGENTS.md](../../../adapters/AGENTS.md)
