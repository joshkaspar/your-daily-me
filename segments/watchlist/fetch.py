"""Rotate watchlist items (1/7th per day) and scan configured RSS feeds for matches."""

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
    return " ".join(html.unescape(TAG_RE.sub(" ", text or "")).split())


def parse_date(raw: str | None) -> datetime.datetime | None:
    if not raw:
        return None
    try:
        dt = email.utils.parsedate_to_datetime(raw.strip())
        return dt if dt.tzinfo else dt.replace(tzinfo=datetime.timezone.utc)
    except Exception:
        return None


def load_watchlist(path: Path) -> list[str]:
    if not path.exists():
        return []
    text = path.read_text(encoding="utf-8")
    body = text.split("## Watching", 1)[-1]
    return [l[2:].strip() for l in body.splitlines() if l.startswith("- ") and l[2:].strip()]


def scan_feeds(
    urls: list[str],
    terms: list[str],
    cutoff: datetime.datetime,
    upstream: dict[str, str] | None = None,
) -> list[str]:
    matches: list[str] = []
    # Match on the short name before any " (" or " — " annotation
    clean_terms = [re.split(r"\s*[\(—\-–:]", t)[0].strip().lower() for t in terms]
    clean_terms = [t for t in clean_terms if len(t) >= 3]
    for url in urls:
        try:
            if upstream is not None:
                root = ET.fromstring(upstream[url].encode("utf-8"))
            else:
                req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
                with urllib.request.urlopen(req, timeout=15) as r:
                    root = ET.fromstring(r.read())
        except Exception as e:
            print(f"watchlist: failed to fetch {url}: {e}", file=sys.stderr)
            continue
        feed_title = strip_html(root.findtext("./channel/title") or url)
        for item in root.findall(".//item")[:25]:
            title = strip_html(item.findtext("title") or "")
            desc = strip_html(item.findtext("description") or "")
            dt = parse_date(item.findtext("pubDate"))
            if dt and dt < cutoff:
                continue
            blob = f"{title} {desc}".lower()
            hit = next((t for t in clean_terms if re.search(rf"\b{re.escape(t)}\b", blob)), None)
            if hit:
                matches.append(f"- [match: {hit}] ({feed_title}) {title} — {desc[:300]}")
    return matches


def main() -> None:
    payload: dict[str, Any] = json.loads(sys.stdin.read())
    day = datetime.date.fromisoformat(payload["day"])
    cfg = payload.get("config", {})
    repo_root = Path(payload["repo_root"])
    my_dir = Path(payload.get("my_dir", repo_root / "my"))

    wl_path = Path(cfg.get("file", "my/watchlist.md"))
    if not wl_path.is_absolute():
        candidate = repo_root / wl_path
        wl_path = candidate if candidate.exists() else (my_dir / wl_path.name)

    items = load_watchlist(wl_path)
    if not items:
        print(json.dumps({"prompt_data": "No watchlist configured; omit this section.", "meta": {"has_items": False}}))
        return

    if bool(cfg.get("weekdays_only", False)):
        buckets, slot = 5, day.weekday() % 5
    else:
        buckets, slot = 7, day.toordinal() % 7
    rotation = [x for i, x in enumerate(items) if i % buckets == slot]
    feeds = cfg.get("feeds", [])
    lookback = int(cfg.get("lookback_hours", 48))
    fixture_path = os.environ.get("YDM_FIXTURE")
    upstream: dict[str, str] | None = (
        json.loads(Path(fixture_path).read_text(encoding="utf-8")).get("upstream") if fixture_path else None
    )
    now = (
        datetime.datetime.combine(day, datetime.time(23, 59, 59), tzinfo=datetime.timezone.utc)
        if fixture_path
        else datetime.datetime.now(datetime.timezone.utc)
    )
    cutoff = now - datetime.timedelta(hours=lookback)
    feed_hits = scan_feeds(feeds, items, cutoff, upstream) if feeds else []

    lines = [f"Today's watchlist rotation ({len(rotation)} items): " + "; ".join(rotation)]
    if feed_hits:
        lines.append("Recent feed matches for watchlist items:")
        lines.extend(feed_hits[:12])
    else:
        lines.append("No direct RSS feed matches found today (if you have no confirmed news, omit this section).")

    print(
        json.dumps(
            {
                "prompt_data": "\n".join(lines),
                "meta": {"rotation_count": len(rotation), "feed_hits": len(feed_hits)},
            }
        )
    )


if __name__ == "__main__":
    main()
