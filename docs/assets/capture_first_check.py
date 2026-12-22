"""Run the zero-credit setup check in a clean tracked-files temp checkout and render docs/assets/first-check.svg."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import textwrap
from html import escape
from pathlib import Path

ASSETS_DIR = Path(__file__).resolve().parent
REPO_ROOT = ASSETS_DIR.parent.parent
OUT_PATH = ASSETS_DIR / "first-check.svg"

KEEP_ENV = ("PATH", "LANG", "LC_ALL", "SSL_CERT_FILE", "SSL_CERT_DIR", "REQUESTS_CA_BUNDLE", "SYSTEMROOT")
MAX_COLS = 92


def clean_python() -> str:
    venv_py = REPO_ROOT / ".venv" / "bin" / "python"
    return str(venv_py) if venv_py.exists() else sys.executable


def clean_env(tmp_home: Path) -> dict[str, str]:
    env = {k: os.environ[k] for k in KEEP_ENV if k in os.environ}
    env["HOME"] = str(tmp_home)
    env["PYTHONUTF8"] = "1"
    return env


def stage_tracked_checkout(dst: Path) -> None:
    res = subprocess.run(
        ["git", "ls-files", "-z"],
        cwd=REPO_ROOT,
        capture_output=True,
        check=True,
    )
    for raw in res.stdout.split(b"\x00"):
        if not raw:
            continue
        rel = raw.decode("utf-8")
        src_file = REPO_ROOT / rel
        if not src_file.is_file():
            continue
        dst_file = dst / rel
        dst_file.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src_file, dst_file)


def summarize_dry_run(stdout: str) -> list[str]:
    lines = stdout.splitlines()
    fetch_lines: list[str] = []
    brief_lines: list[str] = []
    prompt_lines: list[str] = []
    section = "fetch"
    for line in lines:
        if line.startswith("=== DRY RUN: COMPOSED BRIEF ==="):
            section = "brief"
            brief_lines.append(line)
            continue
        if line.startswith("=== DRY RUN: DAILY PROMPT ==="):
            section = "prompt"
            prompt_lines.append(line)
            continue
        if section == "fetch" and line.strip():
            fetch_lines.append(line)
        elif section == "brief":
            brief_lines.append(line)
        elif section == "prompt":
            prompt_lines.append(line)

    out: list[str] = []
    out.extend(fetch_lines)
    out.append("")
    out.extend(brief_lines[:7])
    out.append("... [truncated]")
    out.append("")
    out.extend(prompt_lines[:13])
    out.append("... [truncated]")
    return out


def wrap_terminal_lines(raw_lines: list[tuple[str, str]]) -> list[tuple[str, str]]:
    wrapped: list[tuple[str, str]] = []
    for text, kind in raw_lines:
        if not text:
            wrapped.append(("", kind))
            continue
        chunks = textwrap.wrap(
            text,
            width=MAX_COLS,
            replace_whitespace=False,
            drop_whitespace=False,
            break_long_words=True,
            break_on_hyphens=False,
        )
        for chunk in chunks or [""]:
            wrapped.append((chunk, kind))
    return wrapped


def render_svg(rows: list[tuple[str, str]]) -> str:
    w = 860
    line_h = 20
    top_pad = 58
    bot_pad = 22
    h = top_pad + len(rows) * line_h + bot_pad

    colors = {
        "cmd": "#FFE6A8",
        "ok": "#8EC5E8",
        "hdr": "#F6A65B",
        "dim": "#B8B3CC",
        "out": "#F3EAD9",
    }

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        'role="img" aria-labelledby="title desc">',
        "  <title id=\"title\">First check terminal output</title>",
        "  <desc id=\"desc\">Terminal output of python3 core/validate.py and python3 core/run.py "
        "--config my.example/show.yaml --dry-run showing Validation OK, segment fetches, and the composed "
        "brief and daily prompt previews.</desc>",
        f'  <rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="14" fill="#1B1D3A" '
        'stroke="#5A5F8C" stroke-opacity="0.6" stroke-width="1.5"/>',
        f'  <rect x="1" y="1" width="{w - 2}" height="38" rx="14" fill="#23264A"/>',
        f'  <rect x="1" y="25" width="{w - 2}" height="14" fill="#23264A"/>',
        '  <circle cx="22" cy="20" r="5.5" fill="#F28B82"/>',
        '  <circle cx="40" cy="20" r="5.5" fill="#FFE6A8"/>',
        '  <circle cx="58" cy="20" r="5.5" fill="#8EC5E8"/>',
        f'  <text x="{w // 2}" y="24" text-anchor="middle" fill="#B8B3CC" '
        'font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="12">'
        "your-daily-me — setup check</text>",
    ]

    for idx, (line, kind) in enumerate(rows):
        if not line:
            continue
        y = top_pad + idx * line_h
        color = colors.get(kind, "#F3EAD9")
        weight = ' font-weight="600"' if kind in ("cmd", "hdr", "ok") else ""
        parts.append(
            f'  <text x="24" y="{y}" fill="{color}"{weight} '
            'font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" '
            f'font-size="12.5" xml:space="preserve">{escape(line)}</text>'
        )

    parts.append("</svg>\n")
    return "\n".join(parts)


def main() -> None:
    py = clean_python()
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        tmp_home = tmp_path / "home"
        tmp_repo = tmp_path / "repo"
        tmp_home.mkdir()
        tmp_repo.mkdir()
        stage_tracked_checkout(tmp_repo)
        env = clean_env(tmp_home)

        val = subprocess.run(
            [py, "core/validate.py"],
            cwd=tmp_repo,
            env=env,
            text=True,
            capture_output=True,
            timeout=60,
            check=True,
        )
        dry = subprocess.run(
            [py, "core/run.py", "--config", "my.example/show.yaml", "--dry-run"],
            cwd=tmp_repo,
            env=env,
            text=True,
            capture_output=True,
            timeout=180,
            check=True,
        )

    styled: list[tuple[str, str]] = [
        ("$ python3 core/validate.py", "cmd"),
    ]
    for line in val.stdout.strip().splitlines():
        styled.append((line, "ok" if line.startswith("Validation OK") else "out"))
    styled.append(("", "out"))
    styled.append(("$ python3 core/run.py --config my.example/show.yaml --dry-run", "cmd"))

    for line in summarize_dry_run(dry.stdout):
        if line.startswith("=== DRY RUN:"):
            styled.append((line, "hdr"))
        elif line.startswith("Fetching segment") or line.startswith("... [truncated]"):
            styled.append((line, "dim"))
        else:
            styled.append((line, "out"))

    OUT_PATH.write_text(render_svg(wrap_terminal_lines(styled)), encoding="utf-8")
    print(f"Wrote {OUT_PATH.name} ({OUT_PATH.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
