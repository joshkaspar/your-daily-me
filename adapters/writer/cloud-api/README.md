# `cloud-api` writer adapter

Writes your daily episode script over HTTP using Python's standard library — no extra SDKs required. It supports **Gemini**, **OpenAI**, **Anthropic**, and any **OpenAI-compatible local or hosted server** (Ollama, `llama-server`, vLLM, MLX, OpenRouter, Groq, LiteLLM).

## Providers

| `provider:` | Default `base_url` | Endpoint appended | Recommended key | Notes |
|---|---|---|---|---|
| `gemini` | `https://generativelanguage.googleapis.com` | `/v1beta/models/{model}:generateContent` | `GEMINI_API_KEY` | Default in `my.example/show.yaml`. |
| `openai` *(default)* | `https://api.openai.com/v1` | `/chat/completions` | `OPENAI_API_KEY` | Also used for any OpenAI-compatible server via `base_url`. Sends `temperature: 0.7`. Omits `Authorization` header if no key is set (works keyless on local servers). |
| `anthropic` | `https://api.anthropic.com` | `/v1/messages` | `ANTHROPIC_API_KEY` | Hardcodes `max_tokens: 6000` (~4,500 words). |

- Always set `model:` explicitly when using `gemini`, `anthropic`, or a local server — `write.py` defaults `model` to `gpt-4.1-mini` regardless of `provider`.
- Any unknown `provider` value falls through to the `openai` (`/chat/completions`) format.
- Use the provider-specific key name by default (`GEMINI_API_KEY`, `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`). Use `LLM_API_KEY` only for custom OpenAI-compatible endpoints (such as OpenRouter or Groq) where reusing `OPENAI_API_KEY` would clash. The provider key wins when both are set, except when `base_url` (or `LLM_BASE_URL`) is set: then `LLM_API_KEY` comes first, so your OpenAI key isn't sent to another company's server. See [docs/configuration.md](../../../docs/configuration.md#environment-variables-and-secrets) for the full env-var rules.

## Example configurations

**Cloud (Gemini — matches `my.example/show.yaml`):**

```yaml
adapters:
  writer:
    name: cloud-api
    provider: gemini
    model: gemini-3.5-flash-lite
    max_passes: 3
```

**Cloud (OpenAI or Anthropic):**

```yaml
adapters:
  writer:
    name: cloud-api
    provider: anthropic       # or openai
    model: claude-sonnet-4-5  # or gpt-4.1-mini
    max_passes: 3
```

**Local OpenAI-compatible server (Ollama, `llama-server`, vLLM, MLX):**

```yaml
adapters:
  writer:
    name: cloud-api
    provider: openai
    model: your-local-model
    base_url: http://localhost:11434/v1  # must include /v1 for OpenAI-compatible servers
    max_passes: 3
```

You can also pass `base_url` via the `LLM_BASE_URL` environment variable (`show.yaml` takes precedence). Note that for OpenAI-compatible servers, `base_url` must include `/v1` because `write.py` appends `/chat/completions`.

## Configuration options

| Key | Default | What it controls |
|---|---|---|
| `name` | *(required)* | Must be `cloud-api`. |
| `provider` | `"openai"` | `openai`, `anthropic`, or `gemini`. |
| `model` | `"gpt-4.1-mini"` | Model ID sent to the provider. |
| `base_url` | `LLM_BASE_URL`, else provider default | Overrides the API host for any provider. |
| `max_passes` | `3` | Maximum write + check passes per episode (enforced by `core/run.py`). |
| `fetch_articles` | `true` | On Pass 1, ask the model to pick up to `max_articles` URLs from the RSS digest and fetch full article text before writing. |
| `max_articles` | `8` | Maximum number of full articles fetched on Pass 1. |
| `max_chars_per_article` | `4500` | Character cap per fetched article. |

## How it writes

1. **Pass 1 (pick, fetch, write):** When `fetch_articles: true` and the daily prompt contains `URL: https://...` entries from RSS feeds, `write.py` makes a first LLM call to select up to `max_articles` URLs, fetches those HTML pages directly (strictly allowlisted to URLs from the digest; 12-second timeout per URL, 1.5 MB max, skipping pages under 300 characters), and caches the extracted text in a temporary file. It then makes the main LLM call to write the episode script. If the URL picker fails, it falls back to RSS summaries only.
2. **Pass 2+ (rewrites):** If `core/check.py` flags problems, `core/run.py` calls `write.py` again (up to `max_passes`) with the previous draft, the list of problems, and the cached full articles. (Other segment inputs such as weather, almanac, and sayings are not re-sent on rewrite passes.)
3. **Timeouts and errors:** Each HTTP call has a 300-second timeout, and `core/run.py` allows 900 seconds per pass. `write.py` does not retry failed HTTP requests — a network error or non-2xx response stops the run.

## Tips and caveats

- **Cloud test note (`gemini-3.5-flash-lite`):** A full end-to-end run with `provider: gemini` (`gemini-3.5-flash-lite`) and `google-cloud-tts` completed in ~1.5 minutes for a 7.6-minute episode. Lighter cloud models can write stiffer, longer-sentence prose than larger models. The built-in brief asks for short sentences and short, attributed quotes, and the segment briefs include tone examples to steer them.
- **Give local servers enough context.** With `fetch_articles: true`, fetched articles can add up to `8 × 4,500` characters (~9,000 tokens) on top of the brief and RSS digest. Avoid small default context windows (such as 2K–4K): either raise your server's context length or set `fetch_articles: false` (or lower `max_articles` and `max_chars_per_article`).
- **Handle thinking/reasoning output on the server side.** `write.py` strips leading/trailing markdown code fences, but it does **not** strip `<think>...</think>` blocks from `content` (nor filter `"thought": true` parts on Gemini). Long reasoning traces can also exhaust output tokens or hit the 300-second HTTP timeout. Configure your local server to separate reasoning out of `content` (for example `llama-server --jinja` with a reasoning parser) or disable thinking.
- **OpenAI path sends `temperature: 0.7`.** Models that reject custom `temperature` values on `/chat/completions` may return HTTP 400.
- **Model selection matters more than leaderboard scores.** In local testing (`llama-server` + `llama-swap` at 128K context), models with high general benchmark scores still sometimes dropped the `Title:` line, altered verbatim bookends, dumped raw figures, or skipped source attributions; Qwen-family models (`Qwen4-35B-A3B` and `Qwen3.8-27B`) held up best for spoken radio prose and following the brief.
