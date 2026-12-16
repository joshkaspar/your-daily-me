"""Check that the news section uses `...` pauses and names a source for every story."""

from __future__ import annotations

import json
import re
import sys

PAUSE_RE = re.compile(r"^\s*\.\.\.\s*$", re.M)
SOURCED_RE = re.compile(
    r"\b(reports?|reported|reporting|according to|writes|wrote|told|announced|"
    r"said in a statement|published in|a study in|confirms?|citing)\b|"
    r"BBC|NPR|Ars Technica|Verge|Reuters|Associated Press|Science ?Daily|"
    r"Quanta|Technology Review|Willison|Hacker News|Kagi|CNBC|Bloomberg|Guardian|Financial Times",
    re.I,
)
WEATHER_RE = re.compile(r"\b(weather|forecast|high of|low of|rain|showers|sunny|cloudy|breeze|gusts)\b", re.I)


def main() -> int:
    payload = json.loads(sys.stdin.read())
    sections = payload.get("sections", [])
    if not sections:
        return 0

    news_sec = max(sections, key=lambda s: len(PAUSE_RE.findall(s)))
    if len(PAUSE_RE.findall(news_sec)) < 3:
        print("The news section needs a line containing only ... before each new story.")
        return 1

    parts = [p.strip() for p in PAUSE_RE.split(news_sec) if p.strip()]
    problems: list[str] = []
    for idx, part in enumerate(parts, start=1):
        # Skip short opening-only chunk or a merged weather tail at the end of the news section
        if len(part.split()) < 45:
            continue
        if idx == len(parts) and WEATHER_RE.search(part):
            continue
        if not SOURCED_RE.search(part):
            problems.append(f'News story {idx} does not name its source ("according to...", "...reports...").')

    for p in problems:
        print(p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
