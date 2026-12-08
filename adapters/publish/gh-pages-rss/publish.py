"""Publish rolling podcast episodes + RSS feed.xml to an orphan gh-pages branch.

Because daily MP3s would bloat normal git history, this adapter fetches any
existing episodes from the current gh-pages branch, adds today's MP3, prunes
episodes older than `keep_days`, regenerates `feed.xml` and `index.html`, and
force-pushes a fresh single-commit orphan `gh-pages` branch.
"""
from __future__ import annotations

import datetime
import email.utils
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape


def run_git(args: list[str], cwd: Path, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        text=True,
        capture_output=True,
        check=check,
    )


def infer_base_url(repo_root: Path) -> str:
    # Works in GitHub Actions (GITHUB_REPOSITORY) or local git remote origin
    gh_repo = os.environ.get("GITHUB_REPOSITORY", "")
    if not gh_repo:
        r = run_git(["remote", "get-url", "origin"], repo_root, check=False)
        m = re.search(r"github\.com[:/]([^/]+/[^/.]+?)(?:\.git)?$", r.stdout.strip())
        if m:
            gh_repo = m.group(1)
    if "/" in gh_repo:
        owner, repo = gh_repo.split("/", 1)
        return f"https://{owner}.github.io/{repo}"
    return "https://example.github.io/your-daily-me"


def build_feed_xml(
    show: dict[str, Any],
    base_url: str,
    episodes: list[dict[str, Any]],
    cover_filename: str | None,
) -> str:
    base_url = base_url.rstrip("/")
    title = escape(show.get("name", "Your Daily Me"))
    desc = escape(show.get("description", "A personal morning podcast for an audience of one."))
    author = escape(show.get("listener", title))
    cover_tag = f'    <itunes:image href="{escape(base_url)}/{escape(cover_filename)}"/>\n' if cover_filename else ""

    items_xml: list[str] = []
    for ep in sorted(episodes, key=lambda e: e["date"], reverse=True):
        dt = datetime.datetime.fromisoformat(ep["date"] + "T06:00:00+00:00")
        pub_date = email.utils.format_datetime(dt)
        mp3_url = f"{base_url}/episodes/{ep['filename']}"
        guid = f"{base_url}/episodes/{ep['date']}"
        ep_title = escape(ep.get("title") or ep["date"])
        size = int(ep.get("size_bytes", 0))
        dur = int(ep.get("duration_seconds", 0))
        items_xml.append(
            "    <item>\n"
            f"      <title>{ep_title}</title>\n"
            f"      <guid isPermaLink=\"false\">{escape(guid)}</guid>\n"
            f"      <pubDate>{pub_date}</pubDate>\n"
            f"      <enclosure url=\"{escape(mp3_url)}\" length=\"{size}\" type=\"audio/mpeg\"/>\n"
            f"      <itunes:duration>{dur}</itunes:duration>\n"
            "    </item>"
        )

    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd">\n'
        "  <channel>\n"
        f"    <title>{title}</title>\n"
        f"    <link>{escape(base_url)}/</link>\n"
        f"    <description>{desc}</description>\n"
        "    <language>en-us</language>\n"
        f"    <itunes:author>{author}</itunes:author>\n"
        "    <itunes:explicit>false</itunes:explicit>\n"
        f"{cover_tag}"
        + "\n".join(items_xml)
        + "\n  </channel>\n</rss>\n"
    )


def build_index_html(show: dict[str, Any], base_url: str, episodes: list[dict[str, Any]]) -> str:
    title = html.escape(show.get("name", "Your Daily Me"))
    feed_url = html.escape(base_url.rstrip("/") + "/feed.xml")
    rows = "\n".join(
        f'<li><a href="episodes/{html.escape(e["filename"])}">{html.escape(e["date"])} — {html.escape(e["title"])}</a></li>'
        for e in sorted(episodes, key=lambda x: x["date"], reverse=True)
    )
    return (
        "<!doctype html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
        f"<title>{title}</title>"
        "<style>body{font-family:system-ui,sans-serif;max-width:640px;margin:3rem auto;padding:0 1rem;line-height:1.6;}</style>"
        f"</head><body><h1>{title}</h1>"
        f"<p>Podcast RSS feed: <a href=\"feed.xml\"><code>{feed_url}</code></a></p>"
        f"<h2>Recent Episodes</h2><ul>{rows}</ul></body></html>\n"
    )


def main() -> int:
    payload: dict[str, Any] = json.loads(sys.stdin.read())
    show = payload["show"]
    ep = payload["episode"]
    cfg = payload["config"]
    my_dir = Path(payload["my_dir"])
    repo_root = Path(payload["repo_root"])

    branch = cfg.get("branch", "gh-pages")
    keep_days = int(cfg.get("keep_days", 21))
    base_url = cfg.get("base_url") or infer_base_url(repo_root)
    mp3_src = Path(ep["mp3_path"])
    if not mp3_src.exists():
        raise FileNotFoundError(f"MP3 not found: {mp3_src}")

    with tempfile.TemporaryDirectory() as td:
        site = Path(td) / "site"
        ep_dir = site / "episodes"
        ep_dir.mkdir(parents=True)

        # Pull existing gh-pages contents if the branch already exists on origin
        meta_path = site / "episodes.json"
        existing_meta: dict[str, dict[str, Any]] = {}
        fetch = run_git(["fetch", "origin", branch], repo_root, check=False)
        if fetch.returncode == 0:
            archive = subprocess.run(
                ["git", "archive", f"origin/{branch}"],
                cwd=str(repo_root),
                capture_output=True,
                check=False,
            )
            if archive.returncode == 0 and archive.stdout:
                subprocess.run(["tar", "-x", "-C", str(site)], input=archive.stdout, check=True)
                if meta_path.exists():
                    for item in json.loads(meta_path.read_text(encoding="utf-8")):
                        existing_meta[item["date"]] = item

        # Copy today's MP3 and update metadata
        ep_filename = f"{ep['date']}.mp3"
        shutil.copy2(mp3_src, ep_dir / ep_filename)
        existing_meta[ep["date"]] = {
            "date": ep["date"],
            "title": ep.get("title", ep["date"]),
            "filename": ep_filename,
            "size_bytes": mp3_src.stat().st_size,
            "duration_seconds": int(ep.get("duration_seconds", 0)),
        }

        # Prune episodes older than keep_days
        cutoff = datetime.date.today() - datetime.timedelta(days=keep_days)
        kept: list[dict[str, Any]] = []
        for d_str, item in sorted(existing_meta.items()):
            try:
                d = datetime.date.fromisoformat(d_str)
            except ValueError:
                continue
            mp3_file = ep_dir / item["filename"]
            if d < cutoff:
                mp3_file.unlink(missing_ok=True)
            elif mp3_file.exists():
                kept.append(item)

        cover_candidates = [
            (my_dir / "cover.png", "cover.png"),
            (my_dir / "cover.jpg", "cover.jpg"),
            (repo_root / "icons" / "your-daily-me" / "cover" / "cover-3000.png", "cover.png"),
        ]
        cover_filename: str | None = None
        for old_cover in ("cover.png", "cover.jpg"):
            (site / old_cover).unlink(missing_ok=True)
        for src, dest_name in cover_candidates:
            if src.exists():
                shutil.copy2(src, site / dest_name)
                cover_filename = dest_name
                break

        meta_path.write_text(json.dumps(kept, indent=2) + "\n", encoding="utf-8")
        (site / "feed.xml").write_text(build_feed_xml(show, base_url, kept, cover_filename), encoding="utf-8")
        (site / "index.html").write_text(build_index_html(show, base_url, kept), encoding="utf-8")
        (site / ".nojekyll").write_text("", encoding="utf-8")

        if cfg.get("dry_run"):
            print(f"Dry run: built feed.xml with {len(kept)} episode(s) for {base_url}/feed.xml")
            return 0

        # Create a single-commit orphan branch and force-push
        remote_url = run_git(["remote", "get-url", "origin"], repo_root).stdout.strip()
        gh_token = os.environ.get("GITHUB_TOKEN", "")
        if gh_token and remote_url.startswith("https://github.com/"):
            push_url = remote_url.replace("https://github.com/", f"https://x-access-token:{gh_token}@github.com/", 1)
        else:
            push_url = remote_url
        run_git(["init", "-b", branch], site)
        run_git(["config", "user.name", "Your Daily Me Bot"], site)
        run_git(["config", "user.email", "ydm-bot@users.noreply.github.com"], site)
        run_git(["add", "-A"], site)
        run_git(["commit", "-m", f"Publish episode {ep['date']} ({len(kept)} episodes in feed)"], site)
        run_git(["remote", "add", "origin", push_url], site)
        run_git(["push", "--force", "origin", branch], site)
        print(f"Published {ep_filename} to {branch} ({base_url}/feed.xml)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
