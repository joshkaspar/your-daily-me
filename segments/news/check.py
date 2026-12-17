"""Check that the news section uses `...` pauses and names a source for every story."""

from __future__ import annotations

import json
import re
import sys
import urllib.parse
from typing import Any

PAUSE_RE = re.compile(r"^\s*\.\.\.\s*$", re.M)
SOURCED_RE = re.compile(
    r"\b(reports?|reported|reporting|according to|writes|wrote|told|announced|"
    r"said in a statement|published in|a study in|confirms?|citing)\b|"
    r"BBC|NPR|Ars Technica|Verge|Reuters|Associated Press|Science ?Daily|"
    r"Quanta|Technology Review|Willison|Hacker News|Kagi|CNBC|Bloomberg|Guardian|Financial Times",
    re.I,
)
WEATHER_RE = re.compile(r"\b(weather|forecast|high of|low of|rain|showers|sunny|cloudy|breeze|gusts)\b", re.I)
GENERIC_WORDS = {
    "news",
    "feed",
    "rss",
    "blog",
    "stories",
    "articles",
    "home",
    "top",
    "latest",
    "world",
    "technology",
    "science",
    "business",
    "economics",
}
HOST_PREFIXES = ("www.", "feeds.", "rss.", "api.", "news.", "blog.", "m.")
SECOND_LEVEL_TLDS = {"co", "com", "org", "net", "gov", "ac"}
TITLE_SEPARATORS = (" - ", " | ", ": ", " — ", " – ")


def _feed_host_label(url: str) -> str | None:
    host = (urllib.parse.urlparse(url).hostname or "").lower()
    for prefix in HOST_PREFIXES:
        if host.startswith(prefix):
            host = host[len(prefix) :]
            break
    parts = host.split(".")
    if len(parts) >= 3 and len(parts[-1]) == 2 and parts[-2] in SECOND_LEVEL_TLDS:
        parts = parts[:-2]
    elif len(parts) >= 2:
        parts = parts[:-1]
    if parts and len(parts[-1]) >= 4:
        return parts[-1]
    return None


def _extract_dynamic_sources(cfg: dict[str, Any], meta: dict[str, Any]) -> list[str]:
    candidates: list[str] = []
    seen: set[str] = set()

    def add(raw: str) -> None:
        val = raw.strip()
        low = val.lower()
        if len(val) < 3 or low.startswith(("http://", "https://")) or low in GENERIC_WORDS or low in seen:
            return
        seen.add(low)
        candidates.append(val)

    for src in meta.get("sources") or []:
        if not isinstance(src, str):
            continue
        add(src)
        for sep in TITLE_SEPARATORS:
            if sep in src:
                add(src.split(sep, 1)[0])

    feeds = cfg.get("feeds") or {}
    if isinstance(feeds, dict):
        for urls in feeds.values():
            if not isinstance(urls, list):
                continue
            for url in urls:
                label = _feed_host_label(str(url))
                if label:
                    add(label)

    for extra in cfg.get("extra_sources") or []:
        if isinstance(extra, str) and extra.strip():
            add(extra)

    return candidates


def main() -> int:
    payload = json.loads(sys.stdin.read())
    sections = payload.get("sections", [])
    if not sections:
        return 0

    news_sec = max(sections, key=lambda s: len(PAUSE_RE.findall(s)))
    if len(PAUSE_RE.findall(news_sec)) < 3:
        print("The news section needs a line containing only ... before each new story.")
        return 1

    dynamic = _extract_dynamic_sources(payload.get("config") or {}, payload.get("meta") or {})
    sourced_re = (
        re.compile(SOURCED_RE.pattern + "|" + "|".join(rf"\b{re.escape(c)}\b" for c in dynamic), re.I)
        if dynamic
        else SOURCED_RE
    )

    parts = [p.strip() for p in PAUSE_RE.split(news_sec) if p.strip()]
    problems: list[str] = []
    for idx, part in enumerate(parts, start=1):
        # Skip short opening-only chunk or a merged weather tail at the end of the news section
        if len(part.split()) < 45:
            continue
        if idx == len(parts) and WEATHER_RE.search(part):
            continue
        if not sourced_re.search(part):
            problems.append(f'News story {idx} does not name its source ("according to...", "...reports...").')

    for p in problems:
        print(p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
