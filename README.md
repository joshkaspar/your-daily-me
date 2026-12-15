![Your Daily Me](icons/banner/banner-wide.png)

# Your Daily Me

A modular, agent-customizable morning podcast for an audience of one.

Fork the repo, point your coding agent at it, and build a daily 8–10 minute podcast tailored to your beats, weather, interests, hardware, and hosting — then contribute your new segments or hardware setups back so everyone benefits.

## Quick Start

### Option A: No Terminal Required (Claude Code Web / Codex Web)
1. **Fork** this repository on GitHub.
2. Open your fork in **Claude Code on the web** or **Codex Web** and paste:
   > `Read .agents/skills/setup/SKILL.md and help me set up my daily podcast.`
3. Merge the PR your agent opens on your fork.
4. In your fork's **Settings → Secrets and variables → Actions**, add your writer API key (default: `GEMINI_API_KEY`; also supports `OPENAI_API_KEY` or `ANTHROPIC_API_KEY`).
5. Enable **Settings → Pages** → **Deploy from a branch** → `gh-pages` / `/ (root)`, then trigger **Actions → Daily Podcast → Run workflow**.
6. Subscribe in any podcast app to `https://<your-username>.github.io/<your-repo>/feed.xml`.

### Option B: Local CLI / Coding Agent
1. Fork and clone the repo.
2. Run the **`setup` skill** (`.agents/skills/setup/SKILL.md`) with your coding agent — or manually copy `my.example/` to `my/` and `adapters/schedule/github-actions/daily.yml` to `.github/workflows/daily.yml`.
3. Test locally without spending API credits:
   ```bash
   pip install -r requirements.txt
   python3 core/validate.py
   python3 core/run.py --config my.example/show.yaml --dry-run
   ```
4. Commit `my/` and `.github/workflows/daily.yml` to your fork, add your API key in GitHub Secrets, and enable GitHub Pages.

> **Privacy note:** Free GitHub Pages sites are public. Keep personal details in your show config light, or swap in a private publish adapter.

## Choosing a Voice & Cost Tier

**[Listen to all voice samples side-by-side →](https://joshkaspar.github.io/ydm-public/)** (same 27-second script, same `-16 LUFS` broadcast mastering across every tier):
- **Free local CPU:** [phonon-31m samples](adapters/voice/phonon-31m/README.md) (`Juniper`, `Miles`, `Bryony`, `Edwin`)
- **Card-free cloud (same Gemini key):** [gemini-tts samples](adapters/voice/gemini-tts/README.md) (`Kore`, `Charon` with `speech_metadata.style`)
- **Card-free cloud ($200 credit):** [deepgram-aura samples](adapters/voice/deepgram-aura/README.md) (`Thalia`, `Neptune`)
- **Permanent 1M/mo cloud (GCP billing):** [google-cloud-tts samples](adapters/voice/google-cloud-tts/README.md) (`Chirp 3: HD Kore`, `Charon`)

| Tier | Writer + Voice | Cost & Setup |
|---|---|---|
| **Free local default (1 key, no card)** | `cloud-api` (`GEMINI_API_KEY`) + `phonon-31m` (`Juniper`) | Runs CPU-only on GitHub Actions (~1.5–3 min), Mac, Linux, or Raspberry Pi; no voice API key or credit card. |
| **Card-free cloud voice (1–2 keys, no card)** | `cloud-api` + `gemini-tts` *(same key, auto-falls back to `phonon-31m`)* or `deepgram-aura` *(no-card $200 credit = ~15–31 months)* | Warmer cloud prosody with zero billing risk. |
| **Permanent cloud free tier (billing card)** | `cloud-api` + `google-cloud-tts` | 1M free Chirp 3: HD / Neural2 chars/month ongoing (~2× a daily 14-min show). Requires a GCP billing account. |
| **Fully local hardware** | `cloud-api` pointing at Ollama / `mlx_lm.server` / `llama-server` + `phonon-31m` (or local GPU TTS) | Zero ongoing API costs and full privacy. |

## How It Works

1. **`my/show.yaml`** defines your show: which **segments** to include (any subset, in any order) and which **adapters** (writer LLM, voice TTS, publisher) to use.
2. **`core/run.py`** fetches deterministic data for each segment, composes a single writing brief, runs your writer adapter with automatic `check.py` ear-writing passes, renders a broadcast-mastered MP3 (`-16 LUFS`) via `core/render.py`, and publishes it via your publish adapter.
3. **Procedural podcast cover:** Every show gets a unique cover icon generated from its segment lineup and word weights via [icons/ydm_icon.py](icons/ydm_icon.py), with 13 built-in palettes (`dawn`, `dracula`, `nord`, `catppuccin-mocha`, `gruvbox`, `tokyo-night`, `solarized`, `dark-modern`, `risograph`, `tomorrow-night`, `chinese-colors`, `rose-pine-dawn`, `one-dark` — preview in [icons/preview/terminal-palettes.png](icons/preview/terminal-palettes.png)).
4. **Zero core edits for extensions:** Every segment (`segments/<name>/`) and adapter (`adapters/<role>/<name>/`) is a self-contained folder validated by `core/validate.py` (including offline `fixture.json` tests, AST stdlib import allowlists, `ruff`, and `pyright`).

## Built-In Agent Skills

Invoke these with your coding agent (`.agents/skills/`):

- **`setup`** — Interviews you (voice samples first, then target length, segments, watchlist, and icon palette) and generates `my/` + your personalized cover.
- **`update`** — Pulls upstream changes, previews newly contributed segments/adapters/palettes, and merges safely without touching `my/`.
- **`contribute`** — Scrubs personal data, checks for duplicate PRs, verifies contracts/catalog, and opens a clean upstream PR.
- **`audit`** — Runs a read-only, subtraction-focused code quality audit on a single directory against `AGENTS.md`.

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

## Contributing Segments & Setups

Built a new segment (sports, gardening, deals, horoscopes) or got Your Daily Me running on new hardware (Mac mini Apple Silicon MLX, Raspberry Pi, 8–12GB GPU, self-hosted TTS, Cloudflare R2)?

1. Check open [`help wanted` issues](https://github.com/joshkaspar/ydm-public/issues?q=is%3Aissue+is%3Aopen+label%3A%22help+wanted%22) for wanted community adapters and segments.
2. Follow [AGENTS.md](AGENTS.md), [segments/AGENTS.md](segments/AGENTS.md) (including a deterministic `fixture.json` for `fetch.py`), or [adapters/AGENTS.md](adapters/AGENTS.md) — no edits to `core/` required.
3. Run the `contribute` skill (or `python3 core/validate.py --update-catalog`, `ruff`, and `pyright`) and open a PR with sanitized real output and human sign-off.

## License

Licensed under the [GNU Affero General Public License v3.0](LICENSE) (AGPL-3.0). Personal use and forks are completely free; if you modify and run Your Daily Me as a hosted service for others, you must make your modified source code available under the same license.
