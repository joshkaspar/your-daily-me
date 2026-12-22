"""Pre-fetch configured RSS/Atom feeds into a clean digest for the writer."""

from __future__ import annotations

import datetime
import email.utils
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
    text = TAG_RE.sub(" ", text or "")
    text = html.unescape(text)
    return " ".join(text.split())


def parse_date(raw: str | None) -> datetime.datetime | None:
    if not raw:
        return None
    raw = raw.strip()
    for parser in (
        email.utils.parsedate_to_datetime,
        lambda s: datetime.datetime.fromisoformat(s.replace("Z", "+00:00")),
    ):
        try:
            dt = parser(raw)
            return dt if dt.tzinfo else dt.replace(tzinfo=datetime.timezone.utc)
        except (TypeError, ValueError):
            continue
    return None


def fetch_feed(
    url: str,
    cutoff: datetime.datetime,
    max_items: int,
    upstream: dict[str, str] | None = None,
) -> list[dict[str, str]]:
    if upstream is not None:
        data = upstream[url].encode("utf-8")
    else:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=20) as r:
            data = r.read()
    root = ET.fromstring(data)
    items: list[dict[str, str]] = []

    # RSS <item> or Atom <entry>
    ns_atom = "{http://www.w3.org/2005/Atom}"
    entries = root.findall(".//item")
    is_atom = False
    if not entries:
        entries = root.findall(f".//{ns_atom}entry")
        is_atom = True

    feed_title = (root.findtext("./channel/title") or root.findtext(f"./{ns_atom}title") or url).strip()

    for el in entries:
        if len(items) >= max_items:
            break
        if is_atom:
            title = strip_html(el.findtext(f"{ns_atom}title") or "")
            summary = strip_html(el.findtext(f"{ns_atom}summary") or el.findtext(f"{ns_atom}content") or "")
            pub_raw = el.findtext(f"{ns_atom}published") or el.findtext(f"{ns_atom}updated")
            link_el = el.find(f"{ns_atom}link[@rel='alternate']") or el.find(f"{ns_atom}link")
            link = (link_el.get("href") if link_el is not None else "") or ""
        else:
            title = strip_html(el.findtext("title") or "")
            summary = strip_html(el.findtext("description") or "")
            pub_raw = el.findtext("pubDate") or el.findtext("{http://purl.org/dc/elements/1.1/}date")
            link = (el.findtext("link") or "").strip()

        if not title:
            continue
        dt = parse_date(pub_raw)
        if dt is not None and dt < cutoff:
            continue
        items.append(
            {
                "source": strip_html(feed_title),
                "title": title,
                "url": link.strip(),
                "summary": summary[:420] + ("..." if len(summary) > 420 else ""),
                "published": dt.strftime("%Y-%m-%d %H:%M UTC") if dt else "recent",
            }
        )
    return items


def main() -> None:
    payload: dict[str, Any] = json.loads(sys.stdin.read())
    day = datetime.date.fromisoformat(payload["day"])
    cfg = payload.get("config", {})

    # Mondays default to 48h (or 72h when weekdays_only is set) to cover the weekend
    weekdays_only = bool(cfg.get("weekdays_only", False))
    default_hours = (72 if weekdays_only else 48) if day.weekday() == 0 else 24
    lookback_hours = int(cfg.get("lookback_hours", default_hours))
    max_per_feed = int(cfg.get("max_items_per_feed", 6))
    feeds: dict[str, list[str]] = cfg.get("feeds", {})

    fixture_path = os.environ.get("YDM_FIXTURE")
    upstream: dict[str, str] | None = (
        json.loads(Path(fixture_path).read_text(encoding="utf-8")).get("upstream") if fixture_path else None
    )
    now = (
        datetime.datetime.combine(day, datetime.time(23, 59, 59), tzinfo=datetime.timezone.utc)
        if fixture_path
        else datetime.datetime.now(datetime.timezone.utc)
    )
    cutoff = now - datetime.timedelta(hours=lookback_hours)

    lines: list[str] = []
    counts: dict[str, int] = {}
    sources: list[str] = []
    seen_sources: set[str] = set()
    for beat, urls in feeds.items():
        beat_items: list[dict[str, str]] = []
        for url in urls:
            try:
                beat_items.extend(fetch_feed(url, cutoff, max_per_feed, upstream))
            except Exception as e:
                print(f"news: failed to fetch {url}: {e}", file=sys.stderr)
        counts[beat] = len(beat_items)
        if beat_items:
            lines.append(f"#### {beat}")
            for it in beat_items:
                src = it["source"].strip()
                if src and src not in seen_sources:
                    seen_sources.add(src)
                    sources.append(src)
                line = f"- [{it['source']}] {it['title']} ({it['published']})"
                if it.get("url"):
                    line += f" | URL: {it['url']}"
                if it["summary"]:
                    line += f" — {it['summary']}"
                lines.append(line)

    prompt_data = "\n".join(lines) if lines else "No feed stories fetched today."
    print(json.dumps({"prompt_data": prompt_data, "meta": {"counts": counts, "sources": sources}}))


if __name__ == "__main__":
    main()
