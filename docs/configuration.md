# Configuring your show

Your show is configured in `my/show.yaml` (copied from `my.example/show.yaml` during setup). Relative `--config` paths resolve from the repository root, not the current working directory.

The folder that holds `show.yaml` is your show folder. On each run, `core/run.py` creates `episodes/` and `state/` inside it, and `core/render.py` looks there for an optional `theme.mp3`. Relative file paths inside segment configs (such as `my/watchlist.md` or `my/sayings.md`) resolve inside your show folder if the file already exists there, and otherwise from the repository root.

> `core/validate.py` checks segment and adapter folders, not `my/show.yaml`. To check your show config without calling the writer or spending credits, run:
> ```bash
> python3 core/run.py --config my/show.yaml --dry-run
> ```

Every `show.yaml` has three required top-level keys: `show`, `adapters`, and `segments`.

## `show:` — identity, length, and bookends

| Key | Default | What it sets |
|---|---|---|
| `name` | `"Your Daily Me"` | Show title used in the script brief, MP3 tags (`artist` and `album`), and the RSS feed. |
| `description` | `"A personal morning podcast for an audience of one."` | Podcast description in `feed.xml` (read by `gh-pages-rss`). |
| `listener` | `"the listener"` in the brief; `show.name` in RSS | Who the writer addresses, and the `<itunes:author>` tag in `feed.xml`. Leaving `"you"` puts `you` in the RSS feed; on a public GitHub Pages feed, use a name or handle you are comfortable publishing. |
| `words` | `[1500, 2400]` (`[1100, 2250]` in `my.example/show.yaml`) | `[min, max]` word budget for the full episode. Under 45% of `min` is fatal (no episode); outside `[min, max]` sends the script back for a rewrite pass. |
| `open` | `""` (off) | Exact opening line the script must contain. Blank disables the check. |
| `sign_off` | `""` (off) | Exact closing line the script must end with. Blank disables the check. |
| `multi_speaker` | `false` | Allows `Speaker 1:` / `Speaker 2:` lines in the script when paired with a comma-separated `adapters.voice.voice` list. This is a holdover from an earlier two-host format and isn't actively used on the daily news show. |

### Placeholders in `open` and `sign_off`

`open` and `sign_off` accept Python `{placeholder}` substitutions:

- **Safe for spoken lines:** `{weekday}` (e.g. `Tuesday`), `{month}` (`December`), `{day_ordinal}` (`sixteenth`), `{show_name}`
- **Avoid in spoken lines:** `{day}`, `{year}`, and `{iso}` expand to digits. `core/check.py` flags any digit or symbol (`$ % & # / @ * _` and the like) on spoken lines on every rewrite pass, so use `{day_ordinal}` rather than `{day}` and avoid digits or symbols in both strings. Unknown `{...}` braces raise an error at runtime.

### Changing episode length

Keep `show.words` aligned with the sum of your segments' `words` ranges whenever you add, remove, or resize segments.

- **Longer shows (e.g. 20 minutes / ~3,100 words):** nothing in `core/` or the adapters breaks. Watch two external limits: a 20-minute daily episode is roughly 20,000 characters per day (~600,000 per month), which can cross cloud TTS monthly free tiers, and larger MP3s (~14 MB each) mean you shouldn't raise `publish.keep_days` too high if you publish to GitHub Pages (1 GB soft limit).
- **Very short shows (e.g. 2 minutes / ~300 words):** `core/check.py` scales down cleanly once `show.words` is lowered, and short shows without `news` (such as `weather` + `almanac` or `sayings`) work out of the box. The `news` segment, however, is built for a ~1,000-word block: its brief asks for five or six stories (including a ~250-word lead and a 250–300-word economic indicator), and its check expects at least three `...` pauses (four stories), so a tiny news budget will burn through every rewrite pass. For a 2-minute show, `music: none` also makes more sense than `music: intro_outro`, which adds a 7-second intro, 5-second section stings, and a 9-second outro.

## `adapters:` — writer, voice, and publish

### `adapters.writer`

Required unless you pass `--skip-write`.

| Key | Default | What it sets |
|---|---|---|
| `name` | *(required)* | Writer adapter folder under `adapters/writer/` (built-in: `cloud-api`). |
| `max_passes` | `3` | Maximum writer + check passes per episode. Each pass is another LLM call; if episodes regularly use every pass, fix what triggers the check rather than raising this much higher. |

**`cloud-api` keys** (see `adapters/writer/cloud-api/example_config.yaml`):

- `provider`: `gemini`, `openai`, or `anthropic` (`my.example/show.yaml` uses `gemini`).
- `model`: model ID for that provider (e.g. `gemini-3.5-flash-lite`, `gpt-4.1-mini`, `claude-sonnet-4-5`).
- `base_url` *(optional)*: base URL for any OpenAI-compatible server such as Ollama (`http://localhost:11434/v1`), OpenRouter, vLLM, or MLX.

### `adapters.voice`

Required unless you pass `--skip-render`.

**Core rendering keys** (handled by `core/render.py` for every voice adapter):

| Key | Default | What it sets |
|---|---|---|
| `name` | *(required)* | Voice adapter folder under `adapters/voice/`. |
| `voice` | `"alloy"` | Voice ID passed to the adapter. Use a comma-separated list (e.g. `"Voice1,Voice2"`) only with `show.multi_speaker: true`. |
| `music` | `MUSIC` env var, else `"intro_outro"` | `"intro_outro"` mixes `theme.mp3` (from your show folder, or a generated chord if absent) as intro, section stings, and outro. Any other value (such as `"none"`) disables music. |
| `pause` | `1.1` | Seconds of silence at each `...` pause line inside a section. |
| `section_pause` | `1.6` | Seconds of silence between `===` sections when `music` is not `"intro_outro"`. |
| `mastering` | `"broadcast"` | `"broadcast"` applies EQ and −16 LUFS loudness normalization. Any other value disables mastering. |
| `whisper_url` | `WHISPER_URL` env var, else `""` | OpenAI-compatible Whisper transcription URL for optional audio drift checks. Mainly useful for expressive, non-deterministic local TTS models whose takes vary on retry; deterministic/cloud engines (`google-cloud-tts`, `deepgram-aura`, `phonon-31m`, `kokoro-onnx`) generally don't need it (see [how an episode gets made](how-it-works.md#optional-checking-the-audio-against-the-script)). |
| `retries` | `1` | Extra Whisper drift retries per piece (pieces under 40 words get 2 more). Separate from TTS subprocess crash retries. |
| `max_drift` | `6` | Maximum consecutive mismatched words allowed by the Whisper check (capped at a third of the piece, minimum 2). |

**Adapter-specific keys** (from each voice adapter's `example_config.yaml`):

| Adapter | Extra keys |
|---|---|
| `phonon-31m` *(default)* | `voice` (`Juniper`, `Miles`, `Bryony`, `Edwin`), `lang` (`en`), optional `duration_delta` (`0.0`; negative = faster), `quant` (`f32`, `q8`), `threads` (`2`) |
| `kokoro-onnx` | `voice` (e.g. `am_michael`, `af_heart`), `speed` (`1.0`), `lang` (`en-us`) |
| `openai-tts` | `model` (`gpt-4o-mini-tts`, `tts-1`, `tts-1-hd`, or local model), `voice` (`onyx`, `alloy`, etc.), `speed` (`1.0`), optional `instructions`, optional `base_url` |
| `gemini-tts` | `model` (`gemini-3.8-flash-tts`), `voice` (`Kore`, `Charon`, etc.), `style`, optional `fallback_adapter` (e.g. `phonon-31m`), `fallback_voice` (`Juniper`) |
| `deepgram-aura` | `voice` (e.g. `aura-2-thalia-en`, `aura-2-neptune-en`) |
| `google-cloud-tts` | `voice` (e.g. `en-US-Chirp3-HD-Kore`), `language_code` (`en-US`), `speaking_rate` (`1.0`) |

### `adapters.publish`

Optional. Omit `adapters.publish` (or pass `--skip-publish`) to render MP3s locally without publishing.

- `name` *(required if `publish:` is present)*: built-in is `gh-pages-rss`.
- **`gh-pages-rss` keys:** `branch` (`gh-pages`), `keep_days` (`21`), optional `base_url` (auto-detected from your `git remote` if omitted).

### `adapters.schedule`

Not read by `core/run.py`. Adding a `schedule:` block to `my/show.yaml` has no effect at runtime; GitHub Actions scheduling is controlled by the `cron:` line in `.github/workflows/daily.yml`.

## `segments:` — ordering, sizing, and per-segment options

`segments` is a list run in the order written. Every entry supports these keys:

| Key | Default | What it sets |
|---|---|---|
| `use` | *(required)* | Segment folder name under `segments/`. |
| `words` | Segment manifest `default_words`, else `[100, 300]` | `[min, max]` word range given to the writer for this segment. |
| `merge_with_previous` | Segment manifest default, else `false` | When `true` (and not the first segment), joins onto the previous section with `...` instead of starting a new `===` section (no music sting). |
| `optional` | Segment manifest default, else `false` | Allows the writer to omit the segment and its `===` divider on a quiet day without failing the section-count check. |
| `config` | `{}` | Segment-specific settings passed to its `fetch.py`, `check.py`, and `after.py`. |

### Built-in segment `config:` options

- **`news`** (`segments/news/example_config.yaml`): `max_items_per_feed` (`5`), `feeds` (mapping of topic name → list of RSS/Atom URLs).
- **`weather`** (`segments/weather/example_config.yaml`): `location_name`, `lat`, `lon`, `units` (`fahrenheit` or `celsius`), `timezone` (IANA name such as `America/Los_Angeles`). Defaults to `merge_with_previous: true` so the forecast closes the news section.
- **`watchlist`** (`segments/watchlist/example_config.yaml`): `file` (`my/watchlist.md`), `lookback_hours` (`48`), `feeds` (list of RSS/Atom URLs). Defaults to `optional: true`.
- **`almanac`** (`segments/almanac/example_config.yaml`): `source` (`wikipedia` default, or `writers_almanac`).
- **`sayings`** (`segments/sayings/example_config.yaml`): `file` (`my/sayings.md`), `packs` (optional starter packs: `general`, `science`, `stoics`, `literature`), `offer` (`12`, how many sayings are offered to the writer each day).

## Other files in your show folder

- `my/watchlist.md` and `my/sayings.md`: personal lists read by the `watchlist` and `sayings` segments.
- `my/theme.mp3` *(optional)*: custom intro/sting/outro music used when `adapters.voice.music` is `"intro_outro"`.
- `my/cover.png` *(optional)*: your show's cover art, drawn from your segment lineup by the `setup` skill. It is not regenerated when you change segments; see [icons/README.md](../icons/README.md) for how it works and which palettes are available.

## Environment variables and secrets

Nothing in `core/`, `segments/`, or `adapters/` loads a `.env` file automatically yet (tracked in [issue #2](https://github.com/joshkaspar/ydm-public/issues/2)). When running locally, export keys in your shell (or load your `.env` file before running):

```bash
set -a; source .env; set +a
python3 core/run.py --config my/show.yaml
```

Local OpenAI-compatible servers (Ollama, MLX, vLLM, Kokoro-FastAPI) don't need a key: when no key is set, `cloud-api` and `openai-tts` omit the `Authorization` header.

### API keys and tokens

Use the **provider-specific names** by default. They match each provider's docs, won't collide when you keep multiple keys in your shell or GitHub Actions secrets, and a single `GEMINI_API_KEY` covers both Gemini writing and `gemini-tts`.

| Variable | Used by | Missing behavior |
|---|---|---|
| `GEMINI_API_KEY` | `cloud-api` (`provider: gemini`) and `gemini-tts` | Writer fails at HTTP time; `gemini-tts` exits immediately (missing key does **not** trigger `fallback_adapter`). |
| `OPENAI_API_KEY` | `cloud-api` (`provider: openai`) and `openai-tts` | Omits `Authorization` header (works for keyless local servers; cloud calls fail at HTTP time). |
| `ANTHROPIC_API_KEY` | `cloud-api` (`provider: anthropic`) | Fails at HTTP time. |
| `DEEPGRAM_API_KEY` | `deepgram-aura` | Exits immediately with an error. |
| `GOOGLE_TTS_API_KEY` | `google-cloud-tts` | Exits immediately with an error. |
| `GITHUB_TOKEN` | `gh-pages-rss` | Automatic in GitHub Actions. Only injected for `https://github.com/` remotes; locally, `git push` uses your own git credentials. |

**Generic keys for custom OpenAI-compatible endpoints:**

- `LLM_API_KEY` (writer) and `TTS_API_KEY` (voice) are useful when pointing `cloud-api` or `openai-tts` at a custom `base_url` (OpenRouter, Groq, LiteLLM, or a self-hosted TTS server) so you don't have to reuse or clash with `OPENAI_API_KEY`.
- Lookup order: `cloud-api` checks `LLM_API_KEY` before the provider key, and `openai-tts` checks `TTS_API_KEY` before `OPENAI_API_KEY`. `gemini-tts`, `deepgram-aura`, and `google-cloud-tts` check their provider-specific key first and fall back to `TTS_API_KEY` (unifying this lookup order is tracked in [issue #3](https://github.com/joshkaspar/ydm-public/issues/3)).

### Runtime overrides and flags

Where a setting also exists in `my/show.yaml`, the YAML value wins (except `OMP_NUM_THREADS`).

| Variable | Default / fallback | What it controls |
|---|---|---|
| `LLM_BASE_URL` | `adapters.writer.base_url` → `LLM_BASE_URL` → provider default | Custom base URL for `cloud-api`. |
| `TTS_BASE_URL` | `adapters.voice.base_url` → `TTS_BASE_URL` → `https://api.openai.com/v1` | Custom base URL for `openai-tts`. |
| `MUSIC` | `adapters.voice.music` → `MUSIC` → `"intro_outro"` | Music mode in `core/render.py`. Shadowed if `music:` is present in `show.yaml` (as in `my.example/show.yaml`). |
| `WHISPER_URL` | `adapters.voice.whisper_url` → `WHISPER_URL` → `""` | Enables the optional Whisper audio drift check in `core/render.py`. Shadowed if `whisper_url:` is set in `show.yaml`. |
| `GITHUB_REPOSITORY` | `adapters.publish.base_url` → `GITHUB_REPOSITORY` → `git remote` | `owner/repo` string used by `gh-pages-rss` to build `https://<owner>.github.io/<repo>`. Set automatically by GitHub Actions. |
| `YDM_KOKORO_CACHE` | `adapters.voice.cache_dir` → `YDM_KOKORO_CACHE` → `~/.cache/ydm-kokoro` | Model cache directory for `kokoro-onnx`. |
| `OMP_NUM_THREADS` | Existing env var wins over `adapters.voice.threads` | Thread limit for `kokoro-onnx` (ONNX Runtime). |
| `YDM_FIXTURE` | *(unset)* | Test/validation flag set by `core/validate.py` so segment `fetch.py` scripts return deterministic offline fixture data instead of hitting the network. |

### GitHub Actions secrets

The daily workflow template (`adapters/schedule/github-actions/daily.yml`) forwards all seven API-key secrets (`OPENAI_API_KEY`, `GEMINI_API_KEY`, `ANTHROPIC_API_KEY`, `DEEPGRAM_API_KEY`, `GOOGLE_TTS_API_KEY`, `LLM_API_KEY`, `TTS_API_KEY`) plus `GITHUB_TOKEN`. Unset secrets expand to empty strings and fall through safely.

It does **not** forward the non-secret overrides (`LLM_BASE_URL`, `TTS_BASE_URL`, `WHISPER_URL`, `MUSIC`, `YDM_KOKORO_CACHE`, `OMP_NUM_THREADS`). When running on GitHub Actions, configure those in `my/show.yaml` instead (or add them to `.github/workflows/daily.yml`).
