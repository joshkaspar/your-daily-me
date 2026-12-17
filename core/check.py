"""Check an episode script against universal ear-writing rules and segment checks.

Usage:
    python3 core/check.py <episode_path> --config my/show.yaml --day YYYY-MM-DD [--meta-file meta.json]

Prints one problem per line.
Exit codes:
    0 = clean
    1 = fixable problems (worth another pass by the writer, but publishable)
    2 = fatal / not publishable (missing file, far too short, etc.)
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

from config import REPO_ROOT, load_segment_manifest, load_show_config, render_ritual

PAUSE_RE = re.compile(r"^\s*\.\.\.\s*$", re.M)
SECTION_RE = re.compile(r"^\s*===\s*$", re.M)


def _check_body_lines(body: str, allow_speakers: bool) -> list[str]:
    problems: list[str] = []
    for n, line in enumerate(body.splitlines(), start=2):
        s = line.strip()
        if not s or s == "===" or s == "...":
            continue
        issues: list[str] = []
        if re.search(r"\d", s):
            issues.append("digits (spell numbers out)")
        if re.search(r"https?://|www\.", s):
            issues.append("a URL")
        if re.search(r"[$%&#/@*_`<>\[\]{}|~^]", s):
            issues.append("symbols or markdown")
        if re.match(r"([-+•]|\d+\.)\s", s) or s.startswith(">"):
            issues.append("a list or quote marker")
        if not allow_speakers and re.match(r"Speaker\s+\d", s, re.I):
            issues.append("a Speaker label")
        if re.search(r"\((pause|laughs?|music|beat)\)|\[(pause|laughs?|music)\]", s, re.I):
            issues.append("a stage direction")
        if issues:
            problems.append(f"Line {n} has {', '.join(issues)}: {s[:90]}")
    return problems


def _run_segment_checks(
    seg_entries: list[dict[str, Any]],
    episode_path: Path,
    day: str,
    text: str,
    body: str,
    sections: list[str],
    fetch_meta: dict[str, Any],
    my_dir: Path,
) -> tuple[bool, list[str]]:
    fatal = False
    problems: list[str] = []
    state_dir = my_dir / "state"
    for entry in seg_entries:
        name = entry["use"]
        check_script = REPO_ROOT / "segments" / name / "check.py"
        if not check_script.exists():
            continue
        m = load_segment_manifest(name)
        payload = {
            "day": day,
            "episode_path": str(episode_path),
            "text": text,
            "body": body,
            "sections": sections,
            "config": entry.get("config", {}),
            "words": entry.get("words"),
            "merge_with_previous": bool(entry.get("merge_with_previous", m.get("merge_with_previous", False))),
            "meta": fetch_meta.get(name, {}),
            "state_dir": str(state_dir),
            "my_dir": str(my_dir),
            "repo_root": str(REPO_ROOT),
        }
        proc = subprocess.run(
            [sys.executable, str(check_script)],
            input=json.dumps(payload),
            text=True,
            capture_output=True,
            timeout=60,
        )
        for line in proc.stdout.splitlines():
            if line.strip():
                problems.append(f"[{name}] {line.strip()}")
        if proc.returncode == 2:
            fatal = True
        elif proc.returncode not in (0, 1):
            problems.append(f"[{name}] check.py failed (exit {proc.returncode}): {proc.stderr.strip()[:200]}")
    return fatal, problems


def _check_section_count(seg_entries: list[dict[str, Any]], sections: list[str]) -> list[str]:
    min_sections = 0
    max_sections = 0
    merged_names: list[str] = []
    for idx, entry in enumerate(seg_entries):
        m = load_segment_manifest(entry["use"])
        if idx > 0 and entry.get("merge_with_previous", m.get("merge_with_previous", False)):
            merged_names.append(entry["use"])
            continue
        is_opt = entry.get("optional", m.get("optional", False))
        max_sections += 1
        if not is_opt:
            min_sections += 1

    if max_sections > 0 and not (min_sections <= len(sections) <= max_sections):
        expected = f"{min_sections}" if min_sections == max_sections else f"{min_sections} to {max_sections}"
        msg = f"Found {len(sections)} sections; there must be {expected}, separated by lines containing only ===."
        if len(sections) > max_sections and merged_names:
            msg += f" Do not put === before {', '.join(merged_names)}; use ... instead."
        return [msg]
    return []


def check_episode(
    episode_path: Path,
    cfg: dict[str, Any],
    day: str,
    fetch_meta: dict[str, Any] | None = None,
) -> tuple[int, list[str]]:
    fetch_meta = fetch_meta or {}
    if not episode_path.exists():
        return 2, [f"{episode_path} does not exist"]

    text = episode_path.read_text(encoding="utf-8")
    if not text.strip():
        return 2, [f"{episode_path} is empty"]

    show: dict[str, Any] = cfg["show"]
    problems: list[str] = []
    fatal = False

    first, _, body = text.partition("\n")
    if not re.match(r"Title:\s+\S", first):
        problems.append('The first line must be "Title: <weekday>, <Month> <day>: <headline>".')

    sections = [s.strip() for s in SECTION_RE.split(body) if s.strip()]
    counts = [len(s.split()) for s in sections]
    total = sum(counts)

    min_words, max_words = show.get("words", [1500, 2400])
    if total < int(min_words * 0.45):
        problems.append(f"Only {total} words; an episode needs {min_words:,} to {max_words:,}.")
        fatal = True
    elif not (min_words <= total <= max_words):
        problems.append(
            f"The script is {total} words; it must be {min_words:,} to {max_words:,} "
            f"(sections: {', '.join(map(str, counts))})."
        )

    seg_entries: list[dict[str, Any]] = cfg.get("segments", [])
    problems.extend(_check_section_count(seg_entries, sections))

    problems.extend(_check_body_lines(body, bool(show.get("multi_speaker", False))))

    flat = " ".join(body.split()).replace("\u2019", "'")
    show_name = show.get("name", "Your Daily Me")
    open_tpl = show.get("open", "")
    if open_tpl:
        expected_open = render_ritual(open_tpl, day, show_name).replace("\u2019", "'")
        if expected_open not in flat:
            problems.append(f"The open must include the show's opening words exactly: {expected_open}")

    sign_off_tpl = show.get("sign_off", "")
    if sign_off_tpl:
        expected_sign_off = render_ritual(sign_off_tpl, day, show_name).replace("\u2019", "'")
        if not flat.rstrip().endswith(expected_sign_off):
            problems.append(f"The script must end with the sign-off exactly: {expected_sign_off}")

    my_dir = Path(cfg.get("_my_dir", REPO_ROOT / "my"))
    seg_fatal, seg_problems = _run_segment_checks(
        seg_entries, episode_path, day, text, body, sections, fetch_meta, my_dir
    )
    fatal = fatal or seg_fatal
    problems.extend(seg_problems)

    status = 2 if fatal else (1 if problems else 0)
    return status, problems


def main() -> int:
    ap = argparse.ArgumentParser(description="Check an episode script.")
    ap.add_argument("episode", type=Path)
    ap.add_argument("--config", default="my/show.yaml")
    ap.add_argument("--day", required=True)
    ap.add_argument("--meta-file", type=Path, default=None)
    args = ap.parse_args()

    cfg = load_show_config(args.config)
    meta: dict[str, Any] = (
        json.loads(args.meta_file.read_text(encoding="utf-8")) if args.meta_file and args.meta_file.exists() else {}
    )
    status, problems = check_episode(args.episode, cfg, args.day, meta)
    for p in problems:
        print(p)
    return status


if __name__ == "__main__":
    sys.exit(main())
