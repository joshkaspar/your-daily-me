# Your Daily Me — Roadmap & TODO

## Top Priority (Next Feature)
- [ ] Build `segments/kagi-news/` (or JSON support in `segments/news/`) reading Kagi News structured JSON (`https://news.kagi.com/<category>.json`) for multi-source `short_summary`, `talking_points`, `quote`, and balanced `perspectives` (see `kagisearch/kite-public`)
- [ ] Backport private `your-daily-me` improvements into `ydm-public` (and verify parity before launch):
  - `core/render.py`: strict `just_a_number()` Whisper drift check (Dec 5 — only excuse digit mismatches when every script word in the run is a number word), `last_quiet()` pause-boundary cut (Dec 14 — prevent pauses from stranding a sentence's final word), and one-take gap patching (`0f7abb7`)
  - `core/check.py` + `segments/sayings/brief.md`: closing lead-in anti-spoiler check and brief rule (Dec 14 — stop the writer from repeating half the quote when introducing it)
  - `segments/news/` + `segments/watchlist/`: 72-hour Monday lookback option and 5-weekday watchlist rotation for Mon–Fri schedules (`0af19a8`)

## Voice & Audio Quality
- [x] Research free CPU-only & free-tier cloud TTS options for GitHub Actions (skip `edge-tts` due to GHA IP 403s; top local: Gradium Phonon 31M `ptts` + tuned `kokoro-onnx`; top card-free cloud: Deepgram Aura-2 & Gemini TTS)
- [x] Benchmark Gradium Phonon 31M (`ptts`) vs. tuned `kokoro-onnx` (Phonon 31M `Juniper` won on both quality and speed at ~4.6× RT on 2 threads)
- [x] Build `adapters/voice/phonon-31m/` and make it the new zero-key default + add broadcast warmth EQ & `-16 LUFS` mastering to `core/render.py`
- [x] Curate a set of Phonon 31M voice samples for users to audition and pick from during onboarding (`Juniper`, `Miles`, `Bryony`, `Edwin`)
- [x] Add cloud voice adapters (`deepgram-aura`, `gemini-tts` with local fallback, `google-cloud-tts`)
- [x] Record short voice samples for `deepgram-aura`, `gemini-tts`, and `google-cloud-tts` (all 4 tiers now have apples-to-apples samples on the same script!)
- [ ] Optional: stitch a single multi-voice showcase demo featuring `phonon-31m`, cloud voices, and `wopr` VibeVoice back-to-back

## Reference Setups (Adapters)
- [ ] Add **`wopr`** setup (local Qwen + VibeVoice-7B + Whisper drift check + XML/RSS feed publishing)

## Post-Launch / Wanted Community Adapters (Seed as GitHub Issues)
- [ ] **Mac mini (Apple Silicon):** `launchd` schedule + Ollama/MLX writer + larger MLX voice adapter (`help wanted`, `adapter`)
- [ ] **Raspberry Pi 4/5 (ARM64):** `systemd`/`cron` schedule + `phonon-31m` local voice + `cloud-api` writer (`good first issue`, `adapter`)
- [ ] **8–12GB local GPU:** Ollama/llama.cpp writer + local GPU TTS adapter (`help wanted`, `adapter`)
- [ ] **Card-free cloud voice:** Deepgram Aura-2 (`DEEPGRAM_API_KEY`, $200 no-card credit) or Gemini TTS with local fallback (`good first issue`, `adapter`)

## Editorial & Segment Flexibility
- [x] Generalize default opening and closing text in `my.example/show.yaml` (less tied to one person's taste)
- [x] Make most segments optional so users can compose any subset of segments
- [x] Add more generic / starter sources of quotes for `segments/sayings/`
- [ ] Add `word-of-the-day` optional segment (e.g. Merriam-Webster RSS, ~80–120 words)
- [ ] Add `fake-sponsor` optional segment (short NPR-underwriting style fake sponsor — e.g. everyday feelings like walking into a room and forgetting why — zero external APIs)
- [ ] Optional `show.allow_digits: true` toggle in `core/check.py` + `core/run.py` for cloud TTS models with built-in text normalization (like Google Chirp 3: HD)

## Agent Skills (`.agents/skills/`)
- [x] Build `setup` skill (interview user → generate `my/show.yaml`, watchlist, sayings, personalized cover, and adapters)
- [x] Update `setup` skill to ask about episode length and warn if the chosen length exceeds the user's predicted free API/runner limit (e.g. cloud TTS monthly char caps or GitHub Actions private minutes)
- [x] Build `contribute` skill (strip personal data → conform to `segments/` or `adapters/` contract → run `core/validate.py` → open PR)
- [x] Build `update` skill (pull upstream → show newly contributed segments & setups)

## Branding & Launch Prep
- [x] Make a new cover logo (`cover.jpg`)
- [x] Add terminal palette themes to icon generator
- [x] Integrate icon generating script into the onboarding process (`setup` skill)
- [ ] Human review & edit pass on `README.md` (including a "No terminal / Web Agent Quick Start" for Claude Code Web & Codex Web) and all human-facing docs before going public
- [ ] Upload `icons/banner/banner.png` as GitHub Social Preview (Settings → General → Social preview) when making the repo public
- [ ] Enable GitHub Pages (`main` / `/docs`) on the upstream repo when going public so the Voice Samples page (`docs/index.html`) is live at `https://joshkaspar.github.io/ydm-public/`
- [x] Remove test `my/` config, `.github/workflows/daily.yml`, `origin/gh-pages`, and icon scratch files before going public
