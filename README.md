![Your Daily Me](icons/banner/banner-wide.png)

# Your Daily Me

Your Daily Me sets up a personalized daily podcast: every morning it writes and voices a fresh episode from the news feeds and topics you pick. It names the source of each news story and checks its own script before voicing it. Run it free in the cloud or on your own computer.

[![Validate Contracts](https://github.com/joshkaspar/your-daily-me/actions/workflows/validate.yml/badge.svg)](https://github.com/joshkaspar/your-daily-me/actions/workflows/validate.yml)
[![License: AGPL-3.0](https://img.shields.io/badge/license-AGPL--3.0-blue.svg)](LICENSE)

**[Listen to every voice side by side →](https://joshkaspar.github.io/your-daily-me/)** Every sample reads the same script, so you can pick a voice before you set anything up.

> **Privacy:** On a free GitHub account, GitHub Pages sites are public, so anyone with the link can find and listen to your feed. The feed exposes your topics and listener name, and a public fork also exposes your show's settings (the `my/` folder). Keep personal details out of your show. See [who can see your show](adapters/publish/gh-pages-rss/README.md#who-can-see-your-show).

**It's not a podcast player.** It doesn't find existing shows or audio. Each morning it writes and voices a brand-new episode for an audience of one: you.

You choose the segments (news, weather, an almanac story, your watchlist, a closing saying), the episode length (about 5 to 15 minutes), the voice and where it runs. You customize it by talking to a coding agent. You don't have to edit code yourself.

**Status:** active. I maintain it alone and run it every day for my own show. It began as an AI-written two-host deep dive that never felt real enough. Reused as a short daily newscast, it worked so well I forgot it was AI-generated, so I made it something anyone can set up.

## Quick start (no terminal)

You need a GitHub account and one free writer API key, such as a Gemini key. You don't need a credit card or a computer that stays on.

1. **[Fork](../../fork) this repository.** Look for the <img src=".github/fork.svg" width="14" height="14" alt="fork icon" /> **Fork** button in the top-right, above **About**. On the next page, click **Create fork**.
2. Open your fork in **Claude Code on the web** or **Codex Web** and paste:
   > `Read .agents/skills/setup/SKILL.md and help me set up my daily podcast.`

   Add `Use quick setup.` to answer one short list of questions and take the defaults for the rest.
3. **Merge the pull request** the agent opens in your own fork: open the **Pull requests** tab, open it, click **Merge pull request**, then **Confirm merge**. Never send it to the original project: it contains your personal settings.
4. In **Settings → Secrets and variables → Actions**, add your writer key (for example `GEMINI_API_KEY`).
5. Run **Actions → Daily Podcast → Run workflow** to make your first episode now. Its publish step creates the `gh-pages` branch.
6. When the run finishes, in **Settings → Pages**, choose **Deploy from a branch** → `gh-pages` / `/ (root)`.
7. Subscribe in any podcast app to `https://<your-username>.github.io/<your-repo>/feed.xml`.

After that, a new episode arrives every morning.

To run it on your own machine or check it before you commit, see **[the setup guide](docs/setup.md)**, which also lists what cloud and local setups need. This quick check uses no API credits:

```bash
python3 core/validate.py
python3 core/run.py --config my.example/show.yaml --dry-run
```

## Choosing a voice and writer

**[Listen to every voice side by side →](https://joshkaspar.github.io/your-daily-me/)** Every sample reads the same script, mastered to the same loudness.

- **Local CPU, free, no key:** [`phonon-31m`](adapters/voice/phonon-31m/README.md) (the default) or [`kokoro-onnx`](adapters/voice/kokoro-onnx/README.md). Both run on GitHub's free runners.
- **Cloud, no credit card:** [`gemini-tts`](adapters/voice/gemini-tts/README.md) (reuses your Gemini key; can fall back to a local voice if you set `fallback_adapter`) or [`deepgram-aura`](adapters/voice/deepgram-aura/README.md) (starter credit).
- **Cloud, billing account required:** [`google-cloud-tts`](adapters/voice/google-cloud-tts/README.md) (monthly free allowance) or [`openai-tts`](adapters/voice/openai-tts/README.md) (paid, or any OpenAI-compatible TTS server).

**The writer** can use OpenAI, Anthropic or Gemini, or a local server such as Ollama, `mlx_lm.server` or `llama-server` through `base_url`. With a local server and a local voice, writing and voicing cost nothing and stay on your machine. Fetching sources and publishing still use the internet.

There is also an experimental [`copilot-cli`](adapters/writer/copilot-cli/README.md) writer. It uses the AI credits included with a free GitHub Copilot account, so you need no separate LLM API key. It needs a fine-grained GitHub token with the Copilot Requests permission, saved as the `COPILOT_GITHUB_TOKEN` secret. In one test it used about 0.3 of the 200 free monthly credits per episode pass.

## How it works

`my/show.yaml` lists your segments and adapters (writer, voice, publisher). Each morning `core/run.py`:

1. fetches each segment's material
2. sends that material to the writer to draft one script
3. checks the script and sends it back for a rewrite when checks flag problems
4. voices the script
5. masters the audio to −16 LUFS
6. publishes the episode to your feed

For the details, see [how an episode gets made](docs/how-it-works.md).

**Guides:** [setup](docs/setup.md) · [how it works](docs/how-it-works.md) · [configuration](docs/configuration.md) · [commands and flags](docs/commands.md) · [troubleshooting](docs/troubleshooting.md)

The `setup` skill also draws custom cover art from your segment lineup (regenerate it by hand if you change segments). See the [cover-art guide](icons/README.md) for how the generator works and which palettes you can choose.

## Built-in agent skills

Ask your coding agent to run these skills from `.agents/skills/`:

- **`setup`**: interviews you (hardware and voice first, then length, segments and cover palette), or asks one short list of questions in quick setup, then writes `my/`, your cover and the daily workflow.
- **`update`**: pulls changes from this repository, previews what's new, and merges without touching `my/`.
- **`contribute`**: scrubs personal data from a new segment, adapter or palette, checks for duplicate PRs, and opens a PR upstream.
- **`audit`**: runs a read-only code-quality pass over one directory and reports a numbered list of things to cut.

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
| `writer` | [`copilot-cli`](adapters/writer/copilot-cli/) | Writes episodes with GitHub Copilot CLI, using a Copilot Free account's included AI credits (no separate LLM API key). | Copilot Free plan (about 0.3 AI credits per episode pass) + Node.js for the CLI | @joshkaspar |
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

## Contributing

Built a new segment, or got the show running on new hardware? Every segment (`segments/<name>/`) and adapter (`adapters/<role>/<name>/`) is a self-contained folder, so you don't need to edit `core/`.

1. Check the open [`help wanted` issues](https://github.com/joshkaspar/your-daily-me/issues?q=is%3Aissue+is%3Aopen+label%3A%22help+wanted%22).
2. Follow [AGENTS.md](AGENTS.md) and [segments/AGENTS.md](segments/AGENTS.md) or [adapters/AGENTS.md](adapters/AGENTS.md). A segment needs a deterministic `fixture.json` for its `fetch.py`.
3. Run the `contribute` skill, or check your changes by hand: `python3 core/validate.py --update-catalog`, then `ruff` and `pyright` (CI runs all three), and open a PR.

A PR that touches `core/`, `my/`, `.env` files or `.github/workflows/` fails CI until a maintainer adds the `core-approved` label.

## Getting help

- **Virtual environment won't build:** on Ubuntu or Debian, if `python3 -m venv .venv` says `ensurepip is not available`, run `sudo apt install python3.12-venv`, then try again.
- **Something else went wrong:** see [troubleshooting](docs/troubleshooting.md), which starts with how to read a run's log.
- **Questions and bug reports:** [open a GitHub issue](https://github.com/joshkaspar/your-daily-me/issues). There's no separate place for questions yet.

## License

[GNU Affero General Public License v3.0](LICENSE) (AGPL-3.0). Personal use and forks are free. If you run a modified version as a hosted service for others, you must share your modified source code under the same license.
