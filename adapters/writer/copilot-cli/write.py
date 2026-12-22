"""GitHub Copilot CLI writer adapter (stdlib only).

Runs `copilot -p` once per pass in an empty temp directory with every tool denied,
so the model can only answer. Everything before the `Title:` line is dropped,
because the CLI sometimes narrates before the script.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

TITLE_RE = re.compile(r"^Title:", re.MULTILINE)
DENIED_TOOLS = ["shell", "write", "read", "url", "memory"]
TIMEOUT_S = 800
MAX_PROMPT_CHARS = 100_000


def build_user_prompt(payload: dict[str, Any]) -> str:
    if int(payload["pass_num"]) == 1:
        return (
            payload["prompt"] + "\n\nOutput ONLY the finished episode script starting with `Title: ...`. "
            "Do not include commentary or markdown code fences."
        )
    problem_list = "\n".join(f"- {p}" for p in payload.get("problems", []))
    return (
        "Your previous draft of today's episode had the following issues against the brief:\n"
        f"{problem_list}\n\n"
        "Fix every issue while keeping the reported facts accurate and grounded in the source material. "
        "Output ONLY the complete revised script starting with `Title: ...`.\n\n"
        "--- PREVIOUS DRAFT ---\n"
        f"{payload.get('previous_script', '')}"
    )


def run_copilot(prompt: str, cfg: dict[str, Any]) -> tuple[str, float]:
    if not shutil.which("copilot"):
        raise RuntimeError("`copilot` not found on PATH. Install it with `npm install -g @github/copilot`.")
    if not os.environ.get("COPILOT_GITHUB_TOKEN"):
        raise RuntimeError("COPILOT_GITHUB_TOKEN is not set (needs a fine-grained token with Copilot Requests).")
    if len(prompt) > MAX_PROMPT_CHARS:
        raise RuntimeError(f"Prompt is {len(prompt)} characters; the command line limit is about {MAX_PROMPT_CHARS}.")

    with tempfile.TemporaryDirectory(prefix="ydm-copilot-") as workdir:
        usage_file = Path(workdir) / "usage.json"
        cmd = [
            "copilot",
            "-p",
            prompt,
            "-s",
            "--no-ask-user",
            "--no-custom-instructions",
            "--no-auto-update",
            "--disable-builtin-mcps",
            "--disallow-temp-dir",
            "--max-ai-credits",
            str(cfg.get("max_ai_credits", 3)),
            "--usage-output-file",
            str(usage_file),
        ]
        for tool in DENIED_TOOLS:
            cmd += ["--deny-tool", tool]
        if cfg.get("model"):
            cmd += ["--model", str(cfg["model"])]
        proc = subprocess.run(cmd, cwd=workdir, capture_output=True, text=True, timeout=TIMEOUT_S)
        if proc.returncode != 0:
            raise RuntimeError(f"copilot exited {proc.returncode}: {(proc.stderr or proc.stdout).strip()[-1000:]}")
        credits = 0.0
        if usage_file.exists():
            credits = json.loads(usage_file.read_text(encoding="utf-8")).get("totalNanoAiu", 0) / 1e9
    return proc.stdout, credits


def main() -> int:
    payload: dict[str, Any] = json.loads(sys.stdin.read())
    cfg = payload["config"]
    episode_path = Path(payload["episode_path"])

    user_prompt = f"INSTRUCTIONS:\n{payload['brief']}\n\nTODAY'S INPUTS:\n{build_user_prompt(payload)}"
    raw, credits = run_copilot(user_prompt, cfg)

    match = TITLE_RE.search(raw)
    if not match:
        raise RuntimeError(f"Copilot output has no `Title:` line. Start of output: {raw[:300]!r}")
    script = raw[match.start() :].strip()
    if script.endswith("```"):
        script = script[:-3].strip()

    episode_path.parent.mkdir(parents=True, exist_ok=True)
    episode_path.write_text(script + "\n", encoding="utf-8")
    print(f"Wrote {episode_path.name} ({len(script.split())} words) via copilot-cli, {credits:.2f} AI credits.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
