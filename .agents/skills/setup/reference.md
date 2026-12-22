# Setup Skill Reference

## Step A: Target Setup, Local Models & Voice Selection

Check whether the user has an always-on machine capable of running **local models** (Apple Silicon Mac, Linux GPU box, or Raspberry Pi) before defaulting to cloud APIs — local models cut ongoing API costs to zero and keep personal feeds/scripts private:
- **Local hardware (Mac / Linux GPU / homelab):**
  - **Local LLM writer:** `adapters/writer/cloud-api` works directly with any local OpenAI-compatible server (e.g. Ollama `http://localhost:11434/v1`, `mlx_lm.server`, or `llama-server`) with no API key required.
  - **Local voice:** Offer `phonon-31m` (runs natively on Apple Silicon, x86 Linux, ARM64 Pi, and Windows) plus any GPU/local voice adapters discovered under `adapters/voice/`.
- **Zero-hardware (GitHub Actions):** Default local voice is `phonon-31m` (`Juniper`, Apache 2.0, no API key). Curated news-ready voice samples live in `adapters/voice/phonon-31m/samples/` (`juniper.mp3` US F, `miles.mp3` US M, `bryony.mp3` UK F, `edwin.mp3` UK M; table in `adapters/voice/phonon-31m/README.md`). Cloud alternatives (`openai-tts`, etc.) require an API key.
- **Auditioning:** Play the sample MP3s locally if your environment supports audio playback, or send the user to the interactive voice-samples page (`https://joshkaspar.github.io/your-daily-me/` or `docs/index.html` locally) so they can compare all four tiers in one click:
  - Local CPU: `adapters/voice/phonon-31m/README.md` (`Juniper`, `Miles`, `Bryony`, `Edwin`)
  - Card-free cloud (same Gemini key): `adapters/voice/gemini-tts/README.md` (`Kore`, `Charon`)
  - Card-free cloud ($200 credit): `adapters/voice/deepgram-aura/README.md` (`Thalia`, `Neptune`)
  - Permanent 1M/mo cloud (GCP billing): `adapters/voice/google-cloud-tts/README.md` (`Chirp 3: HD Kore`, `Charon`)

## Step B: Target Length, Free-Tier Budget & Segment Prompts

Ask for the user's **target episode length** (~155 words/min, ~6.5 chars/word) and scale `show.words` (and segment word ranges) to match:

| Preset | Runtime | `show.words` | ~Chars / Month (30 eps) | Notes |
|---|---|---|---|---|
| Brief | ~5–6 min | `[750, 1200]` | ~150k–235k | Tight news or 2–3 segments |
| Standard (default) | ~8–10 min | `[1100, 2250]` | ~215k–440k | Default 4–5 segments |
| Deep | ~12–15 min | `[1800, 2600]` | ~350k–510k | Longer news + full lineup |

**Free-tier budget check (warn before writing config):**
- **GitHub Actions private repo (Free = 2,000 min/mo):** Local `phonon-31m` takes ~3–4 min/day (~90–120 min/mo, well under limit); warn if a custom/slower local setup + long episode would approach 2,000 min/mo.
- **Cloud TTS free tiers:** Warn if `max_words * 6.5 * 30` exceeds the provider's free monthly cap (e.g. Azure F0 = 500k chars/mo, Google Cloud Chirp 3 / Neural2 = 1M chars/mo, ElevenLabs/Cartesia = 10k–20k chars/mo — won't cover daily episodes; Deepgram $200 starter credit covers ~6.67M chars on Aura-2).
- **Cloud LLM writers:** Note approximate token usage (input digest + up to `max_passes` drafts) if using a rate-limited free tier.

Segment prompts:

- **`news`**: Offer starter beats from `my.example/show.yaml` (Technology, AI, Economics, Science) or swap in user-chosen beats and RSS/Atom URLs.
- **`weather`**: Ask for city/region, look up `lat`/`lon`/`timezone`, and confirm `fahrenheit` or `celsius`.
- **`watchlist`**: Ask for 5–10 favorite games, books, authors, shows, films, or musicians; write `- Item` lines under `## Watching` in `my/watchlist.md`.
- **`almanac`**: Default `source: wikipedia` (or `writers_almanac`).
- **`sayings`**: Offer built-in starter packs (`general`, `science`, `stoics`, `literature`) via `packs:` and/or personal quotes in `my/sayings.md`.

## Step C: Procedural Cover & Palette

Explain that the podcast cover is generated procedurally from their exact segment lineup (one wave per segment, thickness scaled from word count). Point them to `icons/preview/terminal-palettes.png` to browse the built-in palettes in `icons/ydm_icon.py`.

Build `--modules` from the user's ordered `segments:` in `my/show.yaml`, using the midpoint of each segment's `words` range (e.g. `words: [1000, 1300]` → `news:1150`):

```bash
python3 icons/ydm_icon.py icon \
  --palette <chosen-palette> \
  --modules <seg1:mid1,seg2:mid2,...> \
  --bleed --size 3000 \
  --png my/cover.png
```

- `adapters/publish/gh-pages-rss/publish.py` publishes `my/cover.png` automatically (falling back to `icons/your-daily-me/cover/cover-3000.png`).
- Pillow is included in `requirements.txt` (`pip install -r requirements.txt`); if it isn't installed locally yet, run `pip install pillow` so `my/cover.png` renders (`publish.py` looks for `my/cover.png` or `my/cover.jpg`, not `my/cover.svg`).

## Step D: Optional Tweaks (`show.*`)

Keep the repo's strong default radio-host tone; only customize `show.name`, `show.listener`, `show.open`, or `show.sign_off` if the user asks.

Default opening & sign-off templates (`{weekday}`, `{month}`, `{day_ordinal}`, `{day}`, `{year}`, `{show_name}`):

```yaml
open: "Good morning. It's {weekday}, {month} {day_ordinal}. This is {show_name}, made this morning, just for you."
sign_off: "That's {show_name}. Until next time."
```

## GitHub Actions Handoff Checklist

After verification passes (`python3 core/run.py --config my/show.yaml --dry-run`, or offline in a web sandbox via `python3 core/validate.py` + `python3 -c "import sys; sys.path.insert(0, 'core'); from config import load_show_config; load_show_config('my/show.yaml')"`):
1. Commit `my/` and `.github/workflows/daily.yml` to the user's fork (if using a web agent like Claude Code Web or Codex Web, **merge the PR your agent opened on your fork** — never open an upstream PR with `my/`).
2. Add the required API key(s) (e.g. `GEMINI_API_KEY`, `OPENAI_API_KEY`, or `ANTHROPIC_API_KEY`) in **GitHub → Settings → Secrets and variables → Actions**.
3. Enable **Settings → Pages → Deploy from a branch → `gh-pages` / `/ (root)`**.
4. Run **Actions → Daily Podcast → Run workflow** to produce the first episode.
5. Subscribe in any podcast app to `https://<username>.github.io/<repo>/feed.xml`.
