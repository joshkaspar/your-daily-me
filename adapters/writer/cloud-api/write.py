"""Cloud / OpenAI-compatible HTTP writer adapter (stdlib only, no SDK deps).

Supports:
  - provider: openai (or any OpenAI-compatible endpoint via base_url, e.g. OpenRouter, Ollama, MLX)
  - provider: anthropic (Messages API)
  - provider: gemini (Generative Language API)
"""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


def post_json(url: str, body: dict[str, Any], headers: dict[str, str], timeout: int = 300) -> dict[str, Any]:
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", **headers},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="ignore")[:500]
        raise RuntimeError(f"HTTP {e.code} from {url}: {detail}") from e


def call_openai(system: str, user: str, model: str, api_key: str, base_url: str) -> str:
    url = base_url.rstrip("/") + "/chat/completions"
    headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
    res = post_json(
        url,
        {
            "model": model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": 0.7,
        },
        headers,
    )
    return res["choices"][0]["message"]["content"]


def call_anthropic(system: str, user: str, model: str, api_key: str, base_url: str) -> str:
    url = base_url.rstrip("/") + "/v1/messages"
    res = post_json(
        url,
        {
            "model": model,
            "max_tokens": 6000,
            "system": system,
            "messages": [{"role": "user", "content": user}],
        },
        {
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
        },
    )
    blocks = [b.get("text", "") for b in res.get("content", []) if b.get("type") == "text"]
    return "\n".join(blocks)


def call_gemini(system: str, user: str, model: str, api_key: str, base_url: str) -> str:
    url = f"{base_url.rstrip('/')}/v1beta/models/{model}:generateContent"
    res = post_json(
        url,
        {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
        },
        {"x-goog-api-key": api_key},
    )
    parts = res["candidates"][0]["content"]["parts"]
    return "".join(p.get("text", "") for p in parts)


def main() -> int:
    payload: dict[str, Any] = json.loads(sys.stdin.read())
    cfg = payload["config"]
    provider = cfg.get("provider", "openai").lower()
    model = cfg.get("model", "gpt-4.1-mini")
    episode_path = Path(payload["episode_path"])

    env_map = {
        "openai": ("LLM_API_KEY", "OPENAI_API_KEY"),
        "anthropic": ("LLM_API_KEY", "ANTHROPIC_API_KEY"),
        "gemini": ("LLM_API_KEY", "GEMINI_API_KEY"),
    }
    api_key = ""
    for var in env_map.get(provider, ("LLM_API_KEY", "OPENAI_API_KEY")):
        if os.environ.get(var):
            api_key = os.environ[var]
            break

    default_urls = {
        "openai": "https://api.openai.com/v1",
        "anthropic": "https://api.anthropic.com",
        "gemini": "https://generativelanguage.googleapis.com",
    }
    base_url = cfg.get("base_url") or os.environ.get("LLM_BASE_URL") or default_urls.get(provider, default_urls["openai"])

    system = payload["brief"]
    if payload["pass_num"] == 1:
        user = (
            payload["prompt"]
            + "\n\nOutput ONLY the finished episode script starting with `Title: ...`. "
            "Do not include commentary or markdown code fences."
        )
    else:
        problem_list = "\n".join(f"- {p}" for p in payload.get("problems", []))
        user = (
            "Your previous draft of today's episode had the following issues against the brief:\n"
            f"{problem_list}\n\n"
            "Fix every issue while keeping the reported facts intact. "
            "Output ONLY the complete revised script starting with `Title: ...`.\n\n"
            "--- PREVIOUS DRAFT ---\n"
            f"{payload.get('previous_script', '')}"
        )

    if provider == "anthropic":
        script = call_anthropic(system, user, model, api_key, base_url)
    elif provider == "gemini":
        script = call_gemini(system, user, model, api_key, base_url)
    else:
        script = call_openai(system, user, model, api_key, base_url)

    # Strip accidental markdown code fences if a model wraps the script
    script = script.strip()
    if script.startswith("```"):
        lines = script.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        script = "\n".join(lines).strip()

    episode_path.parent.mkdir(parents=True, exist_ok=True)
    episode_path.write_text(script + "\n", encoding="utf-8")
    print(f"Wrote {episode_path.name} ({len(script.split())} words) via {provider}/{model}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
