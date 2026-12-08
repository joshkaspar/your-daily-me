"""Offer the next N sayings from Queue in sayings.md and/or built-in starter packs."""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path
from typing import Any

PACKS_DIR = Path(__file__).resolve().parent / "packs"


def parse_bullet_items(text: str) -> list[str]:
    return [line[2:].strip() for line in text.splitlines() if line.startswith("- ") and line[2:].strip()]


def parse_sayings(text: str) -> tuple[str, list[str], list[str]]:
    head, _, rest = text.partition("## Queue")
    queue, _, used = rest.partition("## Used")
    return head, parse_bullet_items(queue), parse_bullet_items(used)


def load_pack_quotes(packs: list[str]) -> list[str]:
    seen: set[str] = set()
    quotes: list[str] = []
    for pack in packs:
        p = PACKS_DIR / f"{pack}.md"
        if not p.exists():
            print(f"Warning: unknown sayings pack '{pack}' (expected {p})", file=sys.stderr)
            continue
        for item in parse_bullet_items(p.read_text(encoding="utf-8")):
            if item not in seen:
                seen.add(item)
                quotes.append(item)
    return quotes


def load_pack_state(state_file: Path) -> list[str]:
    if not state_file.exists():
        return []
    try:
        data = json.loads(state_file.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except json.JSONDecodeError:
        return []


def main() -> None:
    payload: dict[str, Any] = json.loads(sys.stdin.read())
    day = payload["day"]
    cfg = payload.get("config", {})
    repo_root = Path(payload["repo_root"])
    my_dir = Path(payload.get("my_dir", repo_root / "my"))
    state_dir = Path(payload.get("state_dir", my_dir / "state"))

    file_cfg = cfg.get("file", "my/sayings.md")
    path: Path | None = None
    if file_cfg:
        candidate = Path(file_cfg)
        if not candidate.is_absolute():
            direct = repo_root / candidate
            candidate = direct if direct.exists() else (my_dir / candidate.name)
        if candidate.exists():
            path = candidate

    file_queue: list[str] = []
    if path is not None:
        _, q, u = parse_sayings(path.read_text(encoding="utf-8"))
        if not q and u:
            q = list(u)
            random.Random(day).shuffle(q)
        file_queue = q

    packs = cfg.get("packs") or []
    pack_state_file = state_dir / "sayings_packs_used.json"
    pack_queue: list[str] = []
    if packs:
        all_pack = load_pack_quotes(packs)
        used_set = set(load_pack_state(pack_state_file))
        unused = [item for item in all_pack if item not in used_set]
        if not unused and all_pack:
            unused = list(all_pack)
        random.Random(day).shuffle(unused)
        pack_queue = unused

    combined: list[str] = []
    seen: set[str] = set()
    for item in file_queue + pack_queue:
        if item not in seen:
            seen.add(item)
            combined.append(item)

    if not combined:
        print(json.dumps({"prompt_data": "No sayings configured.", "meta": {"choices": []}}))
        return

    offer = int(cfg.get("offer", 12))
    offered = combined[:offer]
    lines = ["Choose ONE of these sayings and quote it verbatim:"]
    for idx, line in enumerate(offered, start=1):
        if " | " in line:
            quote, source = line.rsplit(" | ", 1)
            lines.append(f'{idx}. "{quote}" ({source})')
        else:
            lines.append(f'{idx}. "{line}"')

    print(
        json.dumps(
            {
                "prompt_data": "\n".join(lines),
                "meta": {
                    "choices": offered,
                    "file": str(path) if path is not None else "",
                    "pack_state_file": str(pack_state_file) if packs else "",
                    "packs": packs,
                },
            }
        )
    )


if __name__ == "__main__":
    main()
