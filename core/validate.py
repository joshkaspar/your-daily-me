"""Conformance validator for segments and adapters (used by CI and the contribute skill).

Usage:
    python3 core/validate.py                  # Validate all segments and adapters
    python3 core/validate.py --update-catalog # Regenerate catalog tables in README.md
"""
from __future__ import annotations

import argparse
import py_compile
import re
import sys
from pathlib import Path
from typing import Any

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

PERSONAL_LEAK_RE = re.compile(
    r"(/home/[a-zA-Z0-9._-]+|/Users/[a-zA-Z0-9._-]+|sk-[a-zA-Z0-9]{20,}|ghp_[a-zA-Z0-9]{20,})"
)


def check_no_personal_leaks(path: Path, errors: list[str]) -> None:
    if path.suffix not in (".py", ".md", ".yaml", ".yml", ".sh", ".json", ".txt"):
        return
    text = path.read_text(encoding="utf-8", errors="ignore")
    for lineno, line in enumerate(text.splitlines(), start=1):
        m = PERSONAL_LEAK_RE.search(line)
        if m:
            errors.append(
                f"{path.relative_to(REPO_ROOT)}:{lineno}: possible hardcoded personal path or secret ({m.group(0)})"
            )


def check_python_syntax(path: Path, errors: list[str]) -> None:
    try:
        py_compile.compile(str(path), doraise=True)
    except py_compile.PyCompileError as e:
        errors.append(f"{path.relative_to(REPO_ROOT)}: Python syntax error: {e}")


def validate_segments() -> list[str]:
    errors: list[str] = []
    seg_root = REPO_ROOT / "segments"
    if not seg_root.exists():
        return ["segments/ directory is missing"]

    for d in sorted(seg_root.iterdir()):
        if not d.is_dir() or d.name.startswith("."):
            continue
        manifest_path = d / "manifest.yaml"
        if not manifest_path.exists():
            errors.append(f"segments/{d.name}: missing manifest.yaml")
            continue
        try:
            m = load_yaml(manifest_path)
        except Exception as e:
            errors.append(f"segments/{d.name}/manifest.yaml: invalid YAML: {e}")
            continue

        for field in REQUIRED_SEGMENT_FIELDS:
            if field not in m:
                errors.append(f"segments/{d.name}/manifest.yaml: missing required field '{field}'")

        if m.get("name") != d.name:
            errors.append(
                f"segments/{d.name}/manifest.yaml: 'name' ({m.get('name')!r}) must match directory name ({d.name!r})"
            )

        words = m.get("default_words")
        if not (isinstance(words, list) and len(words) == 2 and all(isinstance(x, int) for x in words)):
            errors.append(f"segments/{d.name}/manifest.yaml: 'default_words' must be [min_int, max_int]")

        if not (d / "brief.md").exists():
            errors.append(f"segments/{d.name}: missing required brief.md")

        if not (d / "example_config.yaml").exists():
            errors.append(f"segments/{d.name}: missing required example_config.yaml")

        for f in sorted(d.rglob("*")):
            if f.is_file():
                check_no_personal_leaks(f, errors)
                if f.suffix == ".py":
                    check_python_syntax(f, errors)

    return errors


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
            if not d.is_dir() or d.name.startswith("."):
                continue
            manifest_path = d / "manifest.yaml"
            if not manifest_path.exists():
                errors.append(f"adapters/{role}/{d.name}: missing manifest.yaml")
                continue
            try:
                m = load_yaml(manifest_path)
            except Exception as e:
                errors.append(f"adapters/{role}/{d.name}/manifest.yaml: invalid YAML: {e}")
                continue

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

            for f in sorted(d.rglob("*")):
                if f.is_file():
                    check_no_personal_leaks(f, errors)
                    if f.suffix == ".py":
                        check_python_syntax(f, errors)

    return errors


def validate_core() -> list[str]:
    errors: list[str] = []
    for f in sorted((REPO_ROOT / "core").glob("*.py")):
        check_python_syntax(f, errors)
        check_no_personal_leaks(f, errors)
    return errors


def render_catalog_markdown() -> str:
    segs = discover_segments()
    ads = discover_adapters()
    lines = ["### Available Segments", "", "| Segment | Description | Words | Optional | Author |", "|---|---|---|---|---|"]
    for s in segs:
        w = s.get("default_words", [0, 0])
        lines.append(
            f"| [`{s['name']}`](segments/{s['name']}/) | {s['description']} | {w[0]}–{w[1]} | "
            f"{'Yes' if s.get('optional') else 'No'} | {s.get('author', '')} |"
        )
    lines += ["", "### Available Adapters", "", "| Role | Adapter | Description | Hardware / Notes | Author |", "|---|---|---|---|---|"]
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
