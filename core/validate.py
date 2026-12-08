"""Conformance validator for segments and adapters (used by CI and the contribute skill).

Usage:
    python3 core/validate.py                  # Validate all segments and adapters
    python3 core/validate.py --update-catalog # Regenerate catalog tables in README.md
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import py_compile
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, cast

from config import (
    REPO_ROOT,
    VALID_ADAPTER_ROLES,
    discover_adapters,
    discover_segments,
    load_yaml,
)

REQUIRED_SEGMENT_FIELDS = ("name", "description", "author", "default_words", "optional")
REQUIRED_ADAPTER_FIELDS = ("name", "role", "description", "author")
ADAPTER_ENTRYPOINTS = {
    "writer": "write.py",
    "voice": "synthesize.py",
    "publish": "publish.py",
    "schedule": "README.md",
}
FETCH_MAX_LINES = 200

PERSONAL_LEAK_RE = re.compile(
    r"(/home/[a-zA-Z0-9._-]+|/Users/[a-zA-Z0-9._-]+|(?<![A-Za-z0-9_])"
    + r"C"
    + r":\\|sk-[a-zA-Z0-9]{20,}|ghp_[a-zA-Z0-9]{20,}|AIza[0-9A-Za-z_-]{35})"
)
EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
ALLOWED_EMAIL_DOMAINS = ("users.noreply.github.com",)
BARE_TYPE_IGNORE_RE = re.compile(r"#\s*type:\s*ignore(?![\w\[])")


def check_no_personal_leaks(path: Path, errors: list[str]) -> None:
    if path.suffix not in (".py", ".md", ".yaml", ".yml", ".sh", ".json", ".txt"):
        return
    rel = path.relative_to(REPO_ROOT)
    text = path.read_text(encoding="utf-8", errors="ignore")
    for lineno, line in enumerate(text.splitlines(), start=1):
        m = PERSONAL_LEAK_RE.search(line)
        if m:
            errors.append(f"{rel}:{lineno}: possible hardcoded personal path or secret ({m.group(0)})")
        for em in EMAIL_RE.finditer(line):
            addr = em.group(0)
            if not any(addr.endswith("@" + dom) for dom in ALLOWED_EMAIL_DOMAINS):
                errors.append(f"{rel}:{lineno}: possible personal email address ({addr})")


def check_python_file(path: Path, errors: list[str], allowed_imports: set[str] | None = None) -> None:
    rel = path.relative_to(REPO_ROOT)
    try:
        py_compile.compile(str(path), doraise=True)
    except py_compile.PyCompileError as e:
        errors.append(f"{rel}: Python syntax error: {e}")
        return

    src = path.read_text(encoding="utf-8")
    for lineno, line in enumerate(src.splitlines(), start=1):
        if BARE_TYPE_IGNORE_RE.search(line):
            errors.append(f"{rel}:{lineno}: bare 'type: ignore' comment not allowed (specify an error code)")

    if allowed_imports is None:
        return
    tree = ast.parse(src, filename=str(rel))
    stdlib = sys.stdlib_module_names
    for node in ast.walk(tree):
        names: list[str] = []
        lineno = 0
        if isinstance(node, ast.Import):
            names = [alias.name.split(".")[0] for alias in node.names]
            lineno = node.lineno
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            names = [node.module.split(".")[0]]
            lineno = node.lineno
        for mod in names:
            if mod not in stdlib and mod not in allowed_imports:
                errors.append(f"{rel}:{lineno}: non-stdlib import '{mod}' not listed in manifest.yaml allowed_imports")


def _allowed_imports_from(manifest: dict[str, Any]) -> set[str]:
    raw: Any = manifest.get("allowed_imports")
    if not isinstance(raw, list):
        return set()
    return {str(item) for item in cast(list[Any], raw)}


def _validate_segment_fixture(d: Path, fetch_py: Path, errors: list[str]) -> None:
    fixture_path = d / "fixture.json"
    if not fixture_path.exists():
        errors.append(f"segments/{d.name}: fetch.py requires a deterministic fixture.json")
        return
    try:
        fixture_raw: Any = json.loads(fixture_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        errors.append(f"segments/{d.name}/fixture.json: invalid JSON: {e}")
        return
    if not isinstance(fixture_raw, dict):
        errors.append(f"segments/{d.name}/fixture.json: must be a JSON object with a 'stdin' mapping")
        return
    fixture = cast(dict[str, Any], fixture_raw)
    if not isinstance(fixture.get("stdin"), dict):
        errors.append(f"segments/{d.name}/fixture.json: must be a JSON object with a 'stdin' mapping")
        return
    stdin_payload = dict(cast(dict[str, Any], fixture["stdin"]))
    with tempfile.TemporaryDirectory() as tmp_dir:
        stdin_payload.setdefault("repo_root", str(REPO_ROOT))
        stdin_payload.setdefault("my_dir", str(REPO_ROOT / "my.example"))
        stdin_payload.setdefault("state_dir", tmp_dir)
        env = {**os.environ, "YDM_FIXTURE": str(fixture_path)}
        proc = subprocess.run(
            [sys.executable, str(fetch_py)],
            input=json.dumps(stdin_payload),
            text=True,
            capture_output=True,
            env=env,
            timeout=15,
        )
    if proc.returncode != 0:
        errors.append(f"segments/{d.name}/fetch.py: fixture run exited {proc.returncode}: {proc.stderr.strip()[:200]}")
        return
    try:
        out_raw: Any = json.loads(proc.stdout)
    except json.JSONDecodeError as e:
        errors.append(f"segments/{d.name}/fetch.py: fixture stdout is not valid JSON: {e}")
        return
    if not isinstance(out_raw, dict):
        errors.append(f"segments/{d.name}/fetch.py: fixture output must be a JSON object")
        return
    out = cast(dict[str, Any], out_raw)
    prompt_data: Any = out.get("prompt_data")
    if not isinstance(prompt_data, str) or not prompt_data.strip():
        errors.append(f"segments/{d.name}/fetch.py: fixture output requires non-empty string 'prompt_data'")
        return
    if "meta" in out and not isinstance(out["meta"], dict):
        errors.append(f"segments/{d.name}/fetch.py: fixture output 'meta' must be a JSON object")
    expect: Any = fixture.get("expect_contains") or []
    if isinstance(expect, list):
        for needle in cast(list[Any], expect):
            if str(needle) not in prompt_data:
                errors.append(f"segments/{d.name}/fetch.py: fixture prompt_data missing expected substring {needle!r}")


def _validate_segment_dir(d: Path, errors: list[str]) -> None:
    manifest_path = d / "manifest.yaml"
    if not manifest_path.exists():
        errors.append(f"segments/{d.name}: missing manifest.yaml")
        return
    try:
        m = load_yaml(manifest_path)
    except Exception as e:
        errors.append(f"segments/{d.name}/manifest.yaml: invalid YAML: {e}")
        return

    for field in REQUIRED_SEGMENT_FIELDS:
        if field not in m:
            errors.append(f"segments/{d.name}/manifest.yaml: missing required field '{field}'")

    if m.get("name") != d.name:
        errors.append(f"segments/{d.name}/manifest.yaml: 'name' ({m.get('name')!r}) must match directory ({d.name!r})")

    words: Any = m.get("default_words")
    if not (
        isinstance(words, list)
        and len(cast(list[Any], words)) == 2
        and all(isinstance(x, int) for x in cast(list[Any], words))
    ):
        errors.append(f"segments/{d.name}/manifest.yaml: 'default_words' must be [min_int, max_int]")

    for req in ("brief.md", "example_config.yaml"):
        if not (d / req).exists():
            errors.append(f"segments/{d.name}: missing required {req}")

    fetch_py = d / "fetch.py"
    if fetch_py.exists():
        line_count = len(fetch_py.read_text(encoding="utf-8").splitlines())
        if line_count > FETCH_MAX_LINES:
            errors.append(f"segments/{d.name}/fetch.py: {line_count} lines exceeds {FETCH_MAX_LINES}-line ceiling")
        _validate_segment_fixture(d, fetch_py, errors)

    allowed = _allowed_imports_from(m)
    for f in sorted(d.rglob("*")):
        if f.is_file():
            check_no_personal_leaks(f, errors)
            if f.suffix == ".py":
                check_python_file(f, errors, allowed_imports=allowed)


def validate_segments() -> list[str]:
    errors: list[str] = []
    seg_root = REPO_ROOT / "segments"
    if not seg_root.exists():
        return ["segments/ directory is missing"]
    for d in sorted(seg_root.iterdir()):
        if d.is_dir() and not d.name.startswith("."):
            _validate_segment_dir(d, errors)
    return errors


def _validate_adapter_dir(role: str, d: Path, errors: list[str]) -> None:
    manifest_path = d / "manifest.yaml"
    if not manifest_path.exists():
        errors.append(f"adapters/{role}/{d.name}: missing manifest.yaml")
        return
    try:
        m = load_yaml(manifest_path)
    except Exception as e:
        errors.append(f"adapters/{role}/{d.name}/manifest.yaml: invalid YAML: {e}")
        return

    for field in REQUIRED_ADAPTER_FIELDS:
        if field not in m:
            errors.append(f"adapters/{role}/{d.name}/manifest.yaml: missing required field '{field}'")

    if m.get("name") != d.name:
        errors.append(
            f"adapters/{role}/{d.name}/manifest.yaml: 'name' ({m.get('name')!r}) must match directory ({d.name!r})"
        )
    if m.get("role") != role:
        errors.append(
            f"adapters/{role}/{d.name}/manifest.yaml: 'role' ({m.get('role')!r}) must match directory ({role!r})"
        )

    entrypoint = ADAPTER_ENTRYPOINTS[role]
    if not (d / entrypoint).exists():
        errors.append(f"adapters/{role}/{d.name}: missing required entrypoint '{entrypoint}'")
    if not (d / "example_config.yaml").exists():
        errors.append(f"adapters/{role}/{d.name}: missing required example_config.yaml")

    allowed = _allowed_imports_from(m)
    for f in sorted(d.rglob("*")):
        if f.is_file():
            check_no_personal_leaks(f, errors)
            if f.suffix == ".py":
                check_python_file(f, errors, allowed_imports=allowed)


def validate_adapters() -> list[str]:
    errors: list[str] = []
    ad_root = REPO_ROOT / "adapters"
    if not ad_root.exists():
        return ["adapters/ directory is missing"]
    for role_dir in sorted(ad_root.iterdir()):
        if not role_dir.is_dir() or role_dir.name.startswith("."):
            continue
        role = role_dir.name
        if role not in VALID_ADAPTER_ROLES:
            errors.append(f"adapters/{role}: unknown role (expected one of {VALID_ADAPTER_ROLES})")
            continue
        for d in sorted(role_dir.iterdir()):
            if d.is_dir() and not d.name.startswith("."):
                _validate_adapter_dir(role, d, errors)
    return errors


def validate_core() -> list[str]:
    errors: list[str] = []
    for f in sorted((REPO_ROOT / "core").glob("*.py")):
        check_python_file(f, errors)
        check_no_personal_leaks(f, errors)
    return errors


def render_catalog_markdown() -> str:
    segs = discover_segments()
    ads = discover_adapters()
    lines = [
        "### Available Segments",
        "",
        "| Segment | Description | Words | Optional | Author |",
        "|---|---|---|---|---|",
    ]
    for s in segs:
        w = s.get("default_words", [0, 0])
        lines.append(
            f"| [`{s['name']}`](segments/{s['name']}/) | {s['description']} | {w[0]}–{w[1]} | "
            f"{'Yes' if s.get('optional') else 'No'} | {s.get('author', '')} |"
        )
    lines += [
        "",
        "### Available Adapters",
        "",
        "| Role | Adapter | Description | Hardware / Notes | Author |",
        "|---|---|---|---|---|",
    ]
    for role in VALID_ADAPTER_ROLES:
        for a in ads.get(role, []):
            notes = a.get("hardware", a.get("cost", ""))
            lines.append(
                f"| `{role}` | [`{a['name']}`](adapters/{role}/{a['name']}/) | {a['description']} | "
                f"{notes} | {a.get('author', '')} |"
            )
    return "\n".join(lines)


def update_readme_catalog() -> None:
    readme = REPO_ROOT / "README.md"
    if not readme.exists():
        return
    text = readme.read_text(encoding="utf-8")
    start_marker = "<!-- CATALOG:START -->"
    end_marker = "<!-- CATALOG:END -->"
    if start_marker not in text or end_marker not in text:
        return
    before, rest = text.split(start_marker, 1)
    _, after = rest.split(end_marker, 1)
    catalog = render_catalog_markdown()
    readme.write_text(f"{before}{start_marker}\n{catalog}\n{end_marker}{after}", encoding="utf-8")
    print("Updated README.md catalog.")


def main() -> int:
    ap = argparse.ArgumentParser(description="Validate Your Daily Me segments, adapters, and core.")
    ap.add_argument("--update-catalog", action="store_true", help="Regenerate catalog tables in README.md")
    args = ap.parse_args()

    errors = validate_core() + validate_segments() + validate_adapters()
    if errors:
        print("Validation FAILED:")
        for e in errors:
            print(f"  - {e}")
        return 1

    segs = discover_segments()
    ads = sum(len(v) for v in discover_adapters().values())
    print(f"Validation OK: {len(segs)} segment(s), {ads} adapter(s).")
    if args.update_catalog:
        update_readme_catalog()
    return 0


if __name__ == "__main__":
    sys.exit(main())
