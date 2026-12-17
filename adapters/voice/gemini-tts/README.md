# Gemini TTS Voice Adapter (`gemini-tts`)

> *Draft — pending maintainer review before public launch.*

Cloud TTS via Google AI Studio's `gemini-3.8-flash-tts` Interactions API (stdlib-only, zero extra SDKs). Reuses the same `GEMINI_API_KEY` as the default `cloud-api` writer, with optional automatic fallback (for example to `phonon-31m`) on any HTTP or network error when `fallback_adapter` is set.

## Curated Voice Samples

Rendered with `style: "clear, warm, natural public-radio news host"` and the default `broadcast` mastering chain (`core/render.py`):

| Voice | Style | Sample |
|---|---|---|
| **Kore** *(default)* | Female — clear, warm public-radio host | [samples/kore.mp3](samples/kore.mp3) |
| **Charon** | Male — grounded, natural news host | [samples/charon.mp3](samples/charon.mp3) |

You can also pass any custom voice ID created with Gemini's Voice Design API directly as `voice:` in `my/show.yaml`.
