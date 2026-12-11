![Your Daily Me](icons/banner/banner-wide.png)

# Your Daily Me

A modular, agent-customizable morning podcast for an audience of one.

Fork the repo, point your coding agent at it, and build a daily 8–10 minute podcast tailored to your beats, weather, interests, hardware, and hosting — then contribute your new segments or hardware setups back so everyone benefits.

## How It Works

1. **`my/show.yaml`** defines your show: which **segments** to include and which **adapters** (writer LLM, voice TTS, publisher) to use.
2. **`core/run.py`** fetches deterministic data for each segment, composes a single writing brief, runs your writer adapter with automatic `check.py` quality passes, renders the MP3 via `core/render.py`, and publishes it via your publish adapter.
3. **Zero core edits for extensions:** Every show segment (`segments/<name>/`) and every infra setup (`adapters/<role>/<name>/`) is a self-contained folder with a strict manifest contract validated by `core/validate.py`.

## Quick Start (Zero-Hardware Cloud + GitHub Pages)

1. Fork this repository.
2. Copy `my.example/` to `my/` and edit `my/show.yaml`, `my/watchlist.md`, and `my/sayings.md` (or ask your coding agent to customize them for you).
3. Copy `adapters/schedule/github-actions/daily.yml` to `.github/workflows/daily.yml`.
4. Add `OPENAI_API_KEY` (or `LLM_API_KEY` + `TTS_API_KEY`) in **Settings → Secrets → Actions**.
5. Enable **Settings → Pages** from the `gh-pages` branch, then run the **Daily Podcast** workflow.
6. Subscribe in any podcast app to `https://<your-username>.github.io/<your-repo>/feed.xml`.

To test locally without spending API credits:

```bash
pip install -r requirements.txt
python3 core/validate.py
python3 core/run.py --config my.example/show.yaml --dry-run
```

## Catalog

<!-- CATALOG:START -->
### Available Segments

| Segment | Description | Words | Optional | Author |
|---|---|---|---|---|
| [`almanac`](segments/almanac/) | Daily historical story: defaults to Wikipedia On This Day, with The Writer's Almanac as a second choice. | 200–300 | Yes | @joshkaspar |
| [`news`](segments/news/) | Daily news roundup from configurable RSS/Atom feeds (tech, AI, economics, science, or your own beats). | 1000–1300 | No | @joshkaspar |
| [`sayings`](segments/sayings/) | Closing section: picks one saying from your queue that fits today's news, quotes it verbatim, and tracks used sayings. | 40–120 | Yes | @joshkaspar |
| [`watchlist`](segments/watchlist/) | Optional 'your corner' segment tracking news about your favorite games, books, films, shows, and artists. | 0–300 | Yes | @joshkaspar |
| [`weather`](segments/weather/) | Today's forecast and the week ahead via Open-Meteo (free, no API key). | 100–150 | Yes | @joshkaspar |

### Available Adapters

| Role | Adapter | Description | Hardware / Notes | Author |
|---|---|---|---|---|
| `writer` | [`cloud-api`](adapters/writer/cloud-api/) | Writes episodes via OpenAI, Anthropic, Gemini, or any OpenAI-compatible HTTP API (zero extra SDKs). | Cloud API (~$0.05–$0.20/day) or any OpenAI-compatible local server | @joshkaspar |
| `voice` | [`deepgram-aura`](adapters/voice/deepgram-aura/) | Cloud TTS via Deepgram Aura-2 / Aura-1 REST API (zero extra SDKs; $200 no-card starter credit covers ~15–31 months). | Cloud API ($200 non-expiring starter credit, no credit card; stops at $0) | @joshkaspar |
| `voice` | [`gemini-tts`](adapters/voice/gemini-tts/) | Cloud TTS via Google AI Studio Gemini TTS (reuses GEMINI_API_KEY; optional automatic local fallback on quota/429 errors). | Cloud API (Google AI Studio free tier, no credit card; configure fallback_adapter for cron reliability) | @joshkaspar |
| `voice` | [`google-cloud-tts`](adapters/voice/google-cloud-tts/) | Cloud TTS via Google Cloud Text-to-Speech (Chirp 3: HD & Neural2; 1M free chars/month ongoing with GCP billing). | Cloud API (1M free chars/month ongoing for Chirp 3: HD or Neural2; requires GCP billing account) | @joshkaspar |
| `voice` | [`kokoro-onnx`](adapters/voice/kokoro-onnx/) | Free local CPU/ONNX TTS using Kokoro-82M (native 24 kHz WAV, no API key, works on GitHub Actions, Mac mini, and Linux). | CPU-only (~2–4 min on GitHub Actions runner; faster on Mac mini / desktop); requires espeak-ng and ~310 MB cached weights | @joshkaspar |
| `voice` | [`openai-tts`](adapters/voice/openai-tts/) | Synthesizes speech via OpenAI's /v1/audio/speech API (or any OpenAI-compatible TTS server like Kokoro-FastAPI). | Cloud API (~$0.15–$0.30/day) or local OpenAI-compatible TTS server | @joshkaspar |
| `voice` | [`phonon-31m`](adapters/voice/phonon-31m/) | Free local CPU TTS using Gradium Phonon 31M via ptts (Apache 2.0, 24 kHz WAV, pure Rust wheel, no API key or PyTorch). | CPU-only (~1.5–3 min on GitHub Actions runner; faster on desktop/Mac); ~65 MB cached weights, no espeak-ng | @joshkaspar |
| `publish` | [`gh-pages-rss`](adapters/publish/gh-pages-rss/) | Publishes a rolling podcast RSS feed (feed.xml + MP3s) to an orphan gh-pages branch (zero git history bloat). | Free on GitHub Pages (note: public on free GitHub accounts) | @joshkaspar |
| `schedule` | [`github-actions`](adapters/schedule/github-actions/) | Runs your daily podcast on a cron schedule in GitHub Actions — zero local hardware required. | GitHub Actions free tier (Ubuntu runner) | @joshkaspar |
<!-- CATALOG:END -->

> **Hear the default free voices:** Listen to curated `phonon-31m` samples (`Juniper`, `Miles`, `Bryony`, `Edwin`) in [adapters/voice/phonon-31m/README.md](adapters/voice/phonon-31m/README.md).

## Contributing Segments & Setups

Built a new segment (sports, gardening, deals, horoscopes) or got Your Daily Me running on new hardware (Mac mini, 8–12GB GPU, self-hosted TTS, Cloudflare R2)?

See [AGENTS.md](AGENTS.md), [segments/AGENTS.md](segments/AGENTS.md), and [adapters/AGENTS.md](adapters/AGENTS.md), run `python3 core/validate.py`, and open a PR — no edits to `core/` required.

## License

Licensed under the [GNU Affero General Public License v3.0](LICENSE) (AGPL-3.0). Personal use and forks are completely free; if you modify and run Your Daily Me as a hosted service for others, you must make your modified source code available under the same license.
