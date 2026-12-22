"""Cloud / OpenAI-compatible HTTP writer adapter (stdlib only, no SDK deps).

Supports:
  - provider: openai (or any OpenAI-compatible endpoint via base_url, e.g. OpenRouter, Ollama, MLX)
  - provider: anthropic (Messages API)
  - provider: gemini (Generative Language API)

When `fetch_articles: true` (default) and the prompt contains RSS `URL: https://...`
entries, Pass 1 runs a fast two-step flow:
  1. Ask the model to pick the best 6–8 story URLs from the RSS digest.
  2. Fetch readable article text for only those allowlisted URLs in Python.
  3. Draft the episode with full article context (so stories have real depth).
"""

from __future__ import annotations

import html
from html.parser import HTMLParser
import json
import os
import re
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

USER_AGENT = "YourDailyMe/1.0 (+https://github.com/joshkaspar/your-daily-me)"
URL_IN_PROMPT_RE = re.compile(r"\bURL:\s*(https?://[^\s|]+)")


class _ArticleExtractor(HTMLParser):
    """Lightweight stdlib readable-text extractor (skips nav/script/style/footer)."""

    SKIP_TAGS = {"script", "style", "noscript", "nav", "footer", "header", "aside", "svg", "form"}

    def __init__(self) -> None:
        super().__init__()
        self._skip_depth = 0
        self._in_p = False
        self._in_article = 0
        self._buf: list[str] = []
        self.article_paras: list[str] = []
        self.all_paras: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        if t in self.SKIP_TAGS:
            self._skip_depth += 1
        elif t in ("article", "main"):
            self._in_article += 1
        elif t == "p" and self._skip_depth == 0:
            self._in_p = True
            self._buf = []

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in self.SKIP_TAGS and self._skip_depth > 0:
            self._skip_depth -= 1
        elif t in ("article", "main") and self._in_article > 0:
            self._in_article -= 1
        elif t == "p" and self._in_p:
            self._in_p = False
            para = " ".join(html.unescape("".join(self._buf)).split())
            if len(para) >= 40:
                self.all_paras.append(para)
                if self._in_article > 0:
                    self.article_paras.append(para)

    def handle_data(self, data: str) -> None:
        if self._in_p and self._skip_depth == 0:
            self._buf.append(data)

    def text(self, max_chars: int = 4500) -> str:
        paras = self.article_paras if len(" ".join(self.article_paras)) >= 400 else self.all_paras
        out: list[str] = []
        total = 0
        for p in paras:
            if total + len(p) > max_chars:
                break
            out.append(p)
            total += len(p) + 2
        return "\n\n".join(out)


def fetch_article_text(url: str, max_chars: int = 4500, timeout: int = 12) -> str | None:
    try:
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": USER_AGENT,
                "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.8",
            },
        )
        with urllib.request.urlopen(req, timeout=timeout) as r:
            ctype = r.headers.get("Content-Type", "")
            if "html" not in ctype and "xml" not in ctype:
                return None
            raw = r.read(1_500_000).decode("utf-8", errors="ignore")
        parser = _ArticleExtractor()
        parser.feed(raw)
        txt = parser.text(max_chars=max_chars)
        return txt if len(txt) >= 300 else None
    except Exception:
        return None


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


def call_llm(provider: str, system: str, user: str, model: str, api_key: str, base_url: str) -> str:
    if provider == "anthropic":
        url = base_url.rstrip("/") + "/v1/messages"
        res = post_json(
            url,
            {
                "model": model,
                "max_tokens": 6000,
                "system": system,
                "messages": [{"role": "user", "content": user}],
            },
            {"x-api-key": api_key, "anthropic-version": "2023-06-01"},
        )
        return "\n".join(b.get("text", "") for b in res.get("content", []) if b.get("type") == "text")

    if provider == "gemini":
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


def pick_and_fetch_articles(
    provider: str,
    model: str,
    api_key: str,
    base_url: str,
    brief: str,
    prompt: str,
    max_articles: int = 8,
    max_chars_per_article: int = 4500,
) -> str:
    allowed_urls = list(dict.fromkeys(URL_IN_PROMPT_RE.findall(prompt)))
    if not allowed_urls:
        return ""

    picker_system = (
        "You are an editorial producer selecting stories for a morning news podcast. "
        "Return ONLY a JSON array of URLs (strings) copied verbatim from the provided feed list."
    )
    picker_user = (
        f"Select up to {max_articles} of the best, most consequential story URLs from the digest below "
        "to cover today's news lineup (lead story, up to two varied tech/AI stories, one strong economic "
        "indicator story with an interesting cause-and-effect 'why', and one or two science stories). "
        "Skip anything already covered in the last seven episodes. Pick a couple of backups in case one "
        "site blocks fetching.\n\n"
        'Output ONLY a raw JSON array of URLs, e.g. ["https://...", "https://..."].\n\n'
        f"{prompt}"
    )

    try:
        raw = call_llm(provider, picker_system, picker_user, model, api_key, base_url).strip()
        m = re.search(r"\[.*\]", raw, flags=re.S)
        chosen = json.loads(m.group(0)) if m else []
    except Exception as e:
        print(f"cloud-api: URL picker failed ({e}); continuing with RSS summaries only.", flush=True)
        return ""

    # Enforce strict allowlist: only fetch URLs that came directly from the RSS digest
    allowed_set = set(allowed_urls)
    to_fetch = [u for u in chosen if isinstance(u, str) and u in allowed_set][:max_articles]
    print(f"cloud-api: picked {len(to_fetch)} article URL(s); fetching full text...", flush=True)

    blocks: list[str] = []
    for url in to_fetch:
        txt = fetch_article_text(url, max_chars=max_chars_per_article)
        if txt:
            print(f"  + fetched {len(txt):,} chars: {url}", flush=True)
            blocks.append(f"### Article: {url}\n{txt}")
        else:
            print(f"  - skipped (blocked/short): {url}", flush=True)

    if not blocks:
        return ""
    return (
        "\n\n## Full article texts for your selected stories\n"
        "Use these full articles for concrete numbers, names, methods, and cause-and-effect depth. "
        "Only report facts present here or in the segment inputs above.\n\n" + "\n\n".join(blocks)
    )


def main() -> int:
    payload: dict[str, Any] = json.loads(sys.stdin.read())
    cfg = payload["config"]
    provider = cfg.get("provider", "openai").lower()
    model = cfg.get("model", "gpt-4.1-mini")
    episode_path = Path(payload["episode_path"])
    pass_num = int(payload["pass_num"])

    default_urls = {
        "openai": "https://api.openai.com/v1",
        "anthropic": "https://api.anthropic.com",
        "gemini": "https://generativelanguage.googleapis.com",
    }
    custom_url = cfg.get("base_url") or os.environ.get("LLM_BASE_URL")
    base_url = custom_url or default_urls.get(provider, default_urls["openai"])

    provider_keys = {"openai": "OPENAI_API_KEY", "anthropic": "ANTHROPIC_API_KEY", "gemini": "GEMINI_API_KEY"}
    provider_key = provider_keys.get(provider, "OPENAI_API_KEY")
    # A custom base_url may be a third-party server; never send it the provider's own key first.
    lookup = ("LLM_API_KEY", provider_key) if custom_url else (provider_key, "LLM_API_KEY")
    api_key = ""
    for var in lookup:
        if os.environ.get(var):
            api_key = os.environ[var]
            break

    system = payload["brief"]
    articles_cache = Path(tempfile.gettempdir()) / f"ydm-articles-{episode_path.stem}.txt"

    if pass_num == 1:
        articles_block = ""
        if cfg.get("fetch_articles", True):
            articles_block = pick_and_fetch_articles(
                provider,
                model,
                api_key,
                base_url,
                system,
                payload["prompt"],
                max_articles=int(cfg.get("max_articles", 8)),
                max_chars_per_article=int(cfg.get("max_chars_per_article", 4500)),
            )
            if articles_block:
                articles_cache.write_text(articles_block, encoding="utf-8")
        user = (
            payload["prompt"]
            + articles_block
            + "\n\nOutput ONLY the finished episode script starting with `Title: ...`. "
            "Do not include commentary or markdown code fences."
        )
    else:
        problem_list = "\n".join(f"- {p}" for p in payload.get("problems", []))
        cached_articles = articles_cache.read_text(encoding="utf-8") if articles_cache.exists() else ""
        user = (
            "Your previous draft of today's episode had the following issues against the brief:\n"
            f"{problem_list}\n\n"
            "Fix every issue while keeping the reported facts accurate and grounded in the source material. "
            "If the script is too short, expand the stories using concrete details from the full articles below. "
            "Output ONLY the complete revised script starting with `Title: ...`.\n\n"
            "--- PREVIOUS DRAFT ---\n"
            f"{payload.get('previous_script', '')}" + cached_articles
        )

    script = call_llm(provider, system, user, model, api_key, base_url).strip()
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
