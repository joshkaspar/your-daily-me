"""Fetch today's almanac story: Wikipedia On This Day (default) or The Writer's Almanac."""

from __future__ import annotations

import datetime
import html
import json
import os
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

USER_AGENT = "YourDailyMe/1.0 (+https://github.com/joshkaspar/your-daily-me)"
TAG_RE = re.compile(r"<[^>]+>")


def strip_html(text: str) -> str:
    return " ".join(html.unescape(TAG_RE.sub(" ", text or "")).split())


def _fixture_upstream() -> dict[str, Any] | None:
    path = os.environ.get("YDM_FIXTURE")
    if not path:
        return None
    return json.loads(Path(path).read_text(encoding="utf-8")).get("upstream")


def fetch_wikipedia(day: datetime.date) -> str | None:
    upstream = _fixture_upstream()
    if upstream is not None:
        data = upstream["wikipedia"]
    else:
        url = f"https://api.wikimedia.org/feed/v1/wikipedia/en/onthisday/selected/{day.month:02d}/{day.day:02d}"
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=20) as r:
            data = json.load(r)
    selected = data.get("selected", [])
    if not selected:
        return None
    lines = [f"Source: Wikipedia On This Day ({day:%B} {day.day}):"]
    for item in selected[:8]:
        year = item.get("year", "")
        text = item.get("text", "").strip()
        extract = ""
        pages = item.get("pages") or []
        if pages and pages[0].get("extract"):
            extract = " " + pages[0]["extract"][:350].strip()
        lines.append(f"- {year}: {text}{extract}")
    return "\n".join(lines)


def fetch_writers_almanac(day: datetime.date) -> str | None:
    upstream = _fixture_upstream()
    if upstream is not None:
        root = ET.fromstring(upstream["writers_almanac"])
    else:
        url = "https://www.garrisonkeillor.com/radio-categories/twa-2018/feed/"
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=20) as r:
            root = ET.fromstring(r.read())
    target = f"{day:%B} {day.day}"
    content_ns = "{http://purl.org/rss/1.0/modules/content/}encoded"
    for item in root.findall(".//item"):
        title = (item.findtext("title") or "").strip()
        if target.lower() in title.lower():
            body = strip_html(item.findtext(content_ns) or item.findtext("description") or "")
            if body:
                return f"Source: The Writer's Almanac ({title}):\n{body[:4500]}"
    return None


def main() -> None:
    payload: dict[str, Any] = json.loads(sys.stdin.read())
    day = datetime.date.fromisoformat(payload["day"])
    cfg = payload.get("config", {})
    primary = cfg.get("source", "wikipedia")

    order = ["wikipedia", "writers_almanac"] if primary == "wikipedia" else ["writers_almanac", "wikipedia"]
    text = None
    used = None
    for src in order:
        try:
            text = fetch_wikipedia(day) if src == "wikipedia" else fetch_writers_almanac(day)
            if text:
                used = src
                break
        except Exception as e:
            print(f"almanac: {src} fetch failed: {e}", file=sys.stderr)

    if not text:
        text = "Almanac sources unavailable today."
    print(json.dumps({"prompt_data": text, "meta": {"source": used}}))


if __name__ == "__main__":
    main()
