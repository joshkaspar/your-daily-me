# `openai-tts` voice adapter

Synthesizes speech via OpenAI's `/v1/audio/speech` API or any OpenAI-compatible local TTS server (such as Kokoro-FastAPI or `llama-swap`). Uses Python's standard library only — no extra SDKs required (`ffmpeg` is used when joining multi-chunk clips).

## Setup

- **OpenAI cloud:** Export `OPENAI_API_KEY` (or add it to GitHub Actions secrets). Requires a funded OpenAI billing account.
- **Local or custom OpenAI-compatible server:** Set `base_url` in `my/show.yaml` (or the `TTS_BASE_URL` environment variable) to your server's `/v1` endpoint. When no API key is set, the adapter omits the `Authorization` header so keyless local servers work out of the box. If your custom endpoint requires a key, set `TTS_API_KEY` so it doesn't clash with `OPENAI_API_KEY`.

*(Note: `openai-tts` checks `TTS_API_KEY` before `OPENAI_API_KEY`, unlike the other cloud voice adapters; unifying that lookup order is tracked in [issue #3](https://github.com/joshkaspar/ydm-public/issues/3). See [docs/configuration.md](../../../docs/configuration.md#environment-variables-and-secrets) for details.)*

## Example configurations

**OpenAI cloud:**

```yaml
adapters:
  voice:
    name: openai-tts
    model: gpt-4o-mini-tts
    voice: onyx
    speed: 1.0
    instructions: "A clear, warm, natural public-radio news host."
    music: intro_outro
```

**Local OpenAI-compatible TTS server:**

```yaml
adapters:
  voice:
    name: openai-tts
    model: kokoro
    voice: am_michael
    base_url: http://localhost:8880/v1
    music: intro_outro
```

## Configuration options

| Key | Default | What it controls |
|---|---|---|
| `name` | *(required)* | Must be `openai-tts`. |
| `model` | `"gpt-4o-mini-tts"` | Model ID (`gpt-4o-mini-tts`, `tts-1`, `tts-1-hd`, or your local server's model ID). |
| `voice` | `"alloy"` *(from `core/render.py`)* | Voice ID. OpenAI voices include `alloy`, `ash`, `ballad`, `coral`, `echo`, `fable`, `onyx`, `nova`, `sage`, `shimmer`. |
| `speed` | `1.0` | Speaking speed multiplier. |
| `instructions` | `""` *(omitted when empty)* | Optional delivery/style prompt (supported by `gpt-4o-mini-tts` and some local servers). |
| `base_url` | `TTS_BASE_URL` env var, else `https://api.openai.com/v1` | Base URL; `/audio/speech` is appended unless `base_url` already ends with `/audio/speech`. |
| `max_chars` | `3800` | Maximum characters per HTTP request; longer pieces are split on sentence boundaries and concatenated with `ffmpeg`. |

Core rendering options (`music`, `pause`, `section_pause`, `mastering`, `whisper_url`) also apply; see [docs/configuration.md](../../../docs/configuration.md#adaptersvoice).

## Notes

- Requests `response_format: "wav"` (hardcoded) with a 300-second HTTP timeout per chunk.
- **Local generative servers (e.g. `breeze-tts-2`):** The `instructions` field works with OpenAI-compatible servers that support it, though in the author's testing `breeze-tts-2` needed its voice-cloning or voice-design features for consistent voice output (not wired up in this adapter).
