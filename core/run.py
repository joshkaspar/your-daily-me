"""Main daily pipeline for Your Daily Me.

Orchestrates:
    1. Load my/show.yaml and recent episodes (7-day dedupe context)
    2. Run each segment's optional fetch.py
    3. Compose unified writing brief + daily prompt
    4. Run configured writer adapter (up to max_passes with core/check.py feedback)
    5. Run each segment's optional after.py (state updates)
    6. Render MP3 via core/render.py + configured voice adapter
    7. Publish via configured publish adapter

Usage:
    python3 core/run.py [--config my/show.yaml] [--day YYYY-MM-DD]
                        [--dry-run] [--skip-write] [--skip-render] [--skip-publish]
"""

from __future__ import annotations

import argparse
import datetime
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

from check import check_episode
from config import (
    REPO_ROOT,
    format_date_vars,
    load_dotenv,
    load_segment_manifest,
    load_show_config,
    render_ritual,
)

SECTION_RE = re.compile(r"^\s*===\s*$", re.M)
PAUSE_RE = re.compile(r"^\s*\.\.\.\s*$", re.M)


def gather_recent(episodes_dir: Path, day_iso: str, lookback_days: int = 7) -> str:
    day = datetime.date.fromisoformat(day_iso)

    def clip(t: str, n: int) -> str:
        w = t.split()
        return " ".join(w[:n]) + (" ..." if len(w) > n else "")

    out: list[str] = []
    for back in range(1, lookback_days + 1):
        d = day - datetime.timedelta(days=back)
        p = episodes_dir / f"{d}.txt"
        if not p.exists():
            continue
        text = p.read_text(encoding="utf-8")
        title, _, body = text.partition("\n")
        sections = [s.strip() for s in SECTION_RE.split(body) if s.strip()]
        out.append(f"{d:%A, %B} {d.day} ({title.removeprefix('Title:').strip()}):")
        if sections:
            for part in PAUSE_RE.split(sections[0]):
                part = " ".join(part.split())
                if part:
                    out.append("  - " + clip(part, 30))
    return "\n".join(out)


def run_segment_fetches(
    cfg: dict[str, Any], day: str, state_dir: Path, my_dir: Path
) -> tuple[dict[str, str], dict[str, Any]]:
    prompt_data: dict[str, str] = {}
    meta: dict[str, Any] = {}
    for entry in cfg["segments"]:
        name = entry["use"]
        fetch_script = REPO_ROOT / "segments" / name / "fetch.py"
        if not fetch_script.exists():
            continue
        payload = {
            "day": day,
            "config": entry.get("config", {}),
            "state_dir": str(state_dir),
            "my_dir": str(my_dir),
            "repo_root": str(REPO_ROOT),
        }
        print(f"Fetching segment '{name}'...", flush=True)
        proc = subprocess.run(
            [sys.executable, str(fetch_script)],
            input=json.dumps(payload),
            text=True,
            capture_output=True,
            timeout=120,
        )
        if proc.returncode != 0:
            print(f"  WARNING: {name}/fetch.py failed: {proc.stderr.strip()[:300]}", flush=True)
            prompt_data[name] = "(data unavailable today)"
            meta[name] = {}
            continue
        try:
            res = json.loads(proc.stdout)
        except json.JSONDecodeError as e:
            print(f"  WARNING: {name}/fetch.py returned invalid JSON: {e}", flush=True)
            prompt_data[name] = proc.stdout.strip()
            meta[name] = {}
            continue
        prompt_data[name] = res.get("prompt_data", "")
        meta[name] = res.get("meta", {})
    return prompt_data, meta


def compose_brief(cfg: dict[str, Any], day: str) -> str:
    show = cfg["show"]
    show_name = show.get("name", "Your Daily Me")
    listener = show.get("listener", "the listener")
    min_w, max_w = show.get("words", [1500, 2400])

    parts = [
        f"# {show_name}: writing brief",
        "",
        f"You write today's episode of **{show_name}**, a personal morning podcast for {listener}.",
        "A voice model reads your script aloud **word for word**. Nobody edits it before it airs. "
        "Write the way a good radio host talks: warm, clear, concrete, and conversational.",
        "",
        "## Universal script format & writing for the ear",
        f"- First line MUST be `Title: <weekday>, <Month> <day>: <short headline>` (not read aloud).",
        f"- Total episode length MUST be **{min_w:,} to {max_w:,} words**.",
        "- Separate major sections with a line containing only `===`.",
        "- Put a line containing only `...` for a short pause between distinct stories or items.",
        "- **No digits.** Spell out every number, date, year, percentage, and dollar amount in words.",
        "- **No symbols or markdown:** no `$`, `%`, `&`, `#`, `/`, `@`, `*`, `_`, URLs, headings, bullets, or emoji.",
        "- No `Speaker` labels and no stage directions like `(pause)` or `[laughs]`.",
        "- Say acronyms the way people say them; spell out anything unusual on first use.",
        "- Short sentences. Commas and full stops set the pace.",
        "- Short quotes only, and say who said them.",
        "- Report only facts from the provided source material. Never invent stories to fill time.",
    ]
    if show.get("open"):
        parts.append("- Begin the very first section with the required opening words from the prompt, verbatim.")
    if show.get("sign_off"):
        parts.append("- End the very last section with the required sign-off from the prompt, verbatim.")
    parts += [
        "",
        "## Segments (in order)",
    ]

    for idx, entry in enumerate(cfg["segments"], start=1):
        name = entry["use"]
        m = load_segment_manifest(name)
        brief_path = REPO_ROOT / "segments" / name / "brief.md"
        seg_brief = brief_path.read_text(encoding="utf-8").strip()
        w = entry.get("words", m.get("default_words", [100, 300]))
        merge = entry.get("merge_with_previous", m.get("merge_with_previous", False))
        opt = entry.get("optional", m.get("optional", False))

        flags: list[str] = []
        if merge and idx > 1:
            flags.append("closes the previous section — do NOT put `===` before it; put `...` before it")
        else:
            flags.append("own section separated by `===`" if idx > 1 else "starts the episode")
        if opt:
            flags.append("OPTIONAL: omit completely, including its `===`, if nothing qualifies today")

        parts.append(f"\n### {idx}. {name} ({w[0]}–{w[1]} words; {'; '.join(flags)})\n")
        parts.append(seg_brief)

    return "\n".join(parts)


def compose_prompt(
    cfg: dict[str, Any],
    day: str,
    episode_path: Path,
    prompt_data: dict[str, str],
    recent: str,
) -> str:
    show = cfg["show"]
    show_name = show.get("name", "Your Daily Me")
    dv = format_date_vars(day)

    lines = [
        f"Today is {dv['weekday']}, {dv['month']} {dv['day']}, {dv['year']}.",
        f"Write today's episode of {show_name}.",
    ]
    if show.get("open"):
        lines.append(f"Required opening words (use verbatim): {render_ritual(show['open'], day, show_name)}")
    if show.get("sign_off"):
        lines.append(
            f"Required sign-off (use verbatim at the very end): {render_ritual(show['sign_off'], day, show_name)}"
        )

    lines.append("\n## Segment inputs for today")
    for entry in cfg["segments"]:
        name = entry["use"]
        data = prompt_data.get(name, "").strip()
        if data:
            lines.append(f"\n### {name}\n{data}")

    lines.append("\n## Recently covered (last 7 episodes — do not repeat unless something new happened)")
    lines.append(recent if recent else "Nothing yet.")
    return "\n".join(lines)


def run_writer(
    writer_cfg: dict[str, Any],
    brief: str,
    prompt: str,
    episode_path: Path,
    pass_num: int,
    previous_script: str = "",
    problems: list[str] | None = None,
) -> None:
    adapter_name = writer_cfg["name"]
    write_script = REPO_ROOT / "adapters" / "writer" / adapter_name / "write.py"
    if not write_script.exists():
        raise FileNotFoundError(f"Writer adapter not found: {write_script}")

    payload = {
        "brief": brief,
        "prompt": prompt,
        "episode_path": str(episode_path),
        "pass_num": pass_num,
        "previous_script": previous_script,
        "problems": problems or [],
        "config": writer_cfg,
    }
    proc = subprocess.run(
        [sys.executable, str(write_script)],
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        timeout=900,
    )
    if proc.stdout.strip():
        print(proc.stdout.strip(), flush=True)
    if proc.returncode != 0:
        raise RuntimeError(f"Writer adapter '{adapter_name}' failed: {proc.stderr.strip()}")


def run_segment_after_hooks(
    cfg: dict[str, Any], day: str, episode_path: Path, meta: dict[str, Any], state_dir: Path, my_dir: Path
) -> None:
    text = episode_path.read_text(encoding="utf-8")
    for entry in cfg["segments"]:
        name = entry["use"]
        after_script = REPO_ROOT / "segments" / name / "after.py"
        if not after_script.exists():
            continue
        payload = {
            "day": day,
            "episode_path": str(episode_path),
            "text": text,
            "config": entry.get("config", {}),
            "meta": meta.get(name, {}),
            "state_dir": str(state_dir),
            "my_dir": str(my_dir),
            "repo_root": str(REPO_ROOT),
        }
        proc = subprocess.run(
            [sys.executable, str(after_script)],
            input=json.dumps(payload),
            text=True,
            capture_output=True,
            timeout=60,
        )
        if proc.stdout.strip():
            print(f"[{name}/after] {proc.stdout.strip()}", flush=True)
        if proc.returncode != 0:
            print(f"  WARNING: {name}/after.py failed: {proc.stderr.strip()[:200]}", flush=True)


def run_publisher(cfg: dict[str, Any], episode_meta: dict[str, Any], my_dir: Path) -> None:
    pub_cfg = cfg["adapters"].get("publish")
    if not pub_cfg:
        print("No publish adapter configured; skipping publish.")
        return
    adapter_name = pub_cfg["name"]
    pub_script = REPO_ROOT / "adapters" / "publish" / adapter_name / "publish.py"
    if not pub_script.exists():
        raise FileNotFoundError(f"Publish adapter not found: {pub_script}")

    payload = {
        "show": cfg["show"],
        "episode": episode_meta,
        "config": pub_cfg,
        "my_dir": str(my_dir),
        "repo_root": str(REPO_ROOT),
    }
    proc = subprocess.run(
        [sys.executable, str(pub_script)],
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        timeout=300,
    )
    if proc.stdout.strip():
        print(proc.stdout.strip(), flush=True)
    if proc.returncode != 0:
        raise RuntimeError(f"Publish adapter '{adapter_name}' failed: {proc.stderr.strip()}")


def main() -> int:
    ap = argparse.ArgumentParser(description="Run the Your Daily Me daily pipeline.")
    ap.add_argument("--config", default="my/show.yaml")
    ap.add_argument("--day", default=datetime.date.today().isoformat())
    ap.add_argument(
        "--dry-run", action="store_true", help="Fetch segments and print brief/prompt without writing or rendering"
    )
    ap.add_argument("--skip-write", action="store_true")
    ap.add_argument("--skip-render", action="store_true")
    ap.add_argument("--skip-publish", action="store_true")
    args = ap.parse_args()

    load_dotenv()
    cfg = load_show_config(args.config)
    my_dir = Path(cfg["_my_dir"])
    episodes_dir = my_dir / "episodes"
    state_dir = my_dir / "state"
    episodes_dir.mkdir(parents=True, exist_ok=True)
    state_dir.mkdir(parents=True, exist_ok=True)

    episode_txt = episodes_dir / f"{args.day}.txt"
    episode_mp3 = episodes_dir / f"{args.day}.mp3"

    prompt_data, fetch_meta = run_segment_fetches(cfg, args.day, state_dir, my_dir)
    recent = gather_recent(episodes_dir, args.day)
    brief = compose_brief(cfg, args.day)
    prompt = compose_prompt(cfg, args.day, episode_txt, prompt_data, recent)

    if args.dry_run:
        print("=== DRY RUN: COMPOSED BRIEF ===")
        print(brief[:1500] + ("\n... [truncated]" if len(brief) > 1500 else ""))
        print("\n=== DRY RUN: DAILY PROMPT ===")
        print(prompt[:2500] + ("\n... [truncated]" if len(prompt) > 2500 else ""))
        return 0

    if not args.skip_write:
        writer_cfg = cfg["adapters"]["writer"]
        max_passes = int(writer_cfg.get("max_passes", 3))
        status = 2
        problems: list[str] = []
        for pass_num in range(1, max_passes + 1):
            print(f"--- Writer pass {pass_num}/{max_passes} ({writer_cfg['name']})", flush=True)
            prev = episode_txt.read_text(encoding="utf-8") if episode_txt.exists() else ""
            run_writer(writer_cfg, brief, prompt, episode_txt, pass_num, prev, problems)
            status, problems = check_episode(episode_txt, cfg, args.day, fetch_meta)
            print(f"check.py status={status} ({len(problems)} problem(s))", flush=True)
            for p in problems:
                print(f"  - {p}", flush=True)
            if status == 0:
                break
        if status == 2:
            print(f"ERROR: no publishable episode produced for {args.day}", file=sys.stderr)
            return 1
        if status == 1:
            print("WARNING: proceeding with minor check warnings above", flush=True)
        run_segment_after_hooks(cfg, args.day, episode_txt, fetch_meta, state_dir, my_dir)

    episode_meta: dict[str, Any] = {
        "title": args.day,
        "date": args.day,
        "script_path": str(episode_txt),
        "mp3_path": str(episode_mp3),
        "duration_seconds": 0,
    }
    if not args.skip_render:
        from render import render_episode

        episode_meta = render_episode(episode_txt, episode_mp3, cfg)

    if not args.skip_publish:
        run_publisher(cfg, episode_meta, my_dir)

    print(f"Done: {args.day}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
