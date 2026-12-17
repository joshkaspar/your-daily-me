# Troubleshooting

Most sections below cover messages in the run's log. The last section covers what you *hear*, which is how most problems show up in practice: a story that cuts off, a strange noise, a pause in the wrong place. Your coding agent can read the log and the code for you: paste the error line and say what you were doing.

Each message below is quoted from the code. Where the cause comes from the author's experience, not from the code, the page says so.

## Reading a run's log

A run prints one line per stage. Warnings start with `WARNING:`, and the run keeps going. A run that stops prints a Python error or `ERROR:`. When something fails, the real reason is almost always the **first** error line, not the last. For example, `TTS failed after retries` only marks the end of the `TTS attempt n/3 failed: …` lines above it.

## Setup and config

| You see | What it means | What to do |
|---|---|---|
| `Show config not found at …` (`core/config.py:63`) | No show file exists at the `--config` path (default `my/show.yaml`). | Copy `my.example/` to `my/`, or pass `--config my.example/show.yaml`. See [setup](setup.md). |
| `… is missing required top-level key: 'show'` (also `adapters` or `segments`) | Your show file lacks one of its three required sections. | Compare it with `my.example/show.yaml`. See [configuration](configuration.md). |
| `Segment 'x' not found at …`, `Adapter 'role/x' not found at …` (`core/config.py:86,98`) | `show.yaml` names a segment or adapter that has no folder (usually a typo). | Check the name against the folders in `segments/` and `adapters/`. |
| `Writer adapter not found`, `Voice adapter not found`, `Publish adapter not found` (`core/run.py:209,273`, `core/render.py:77`) | The name under `adapters.<role>.name` in your show file has no matching script in `adapters/<role>/` (usually a typo). | Check `adapters.<role>.name` in your show file. |
| `ModuleNotFoundError` or `ptts is not installed` / `kokoro-onnx is not installed` | A voice package isn't installed in the Python you are running. | Install it in the same virtual environment you run from; see [setup](setup.md). `kokoro-onnx` also needs `espeak-ng`. |

## Segments

`WARNING: <segment>/fetch.py failed: …` or `… returned invalid JSON` (`core/run.py:92,99`) means one segment couldn't get its data. The run continues and passes `(data unavailable today)` to the writer for that segment; if the segment is optional, the writer can leave it out. Check your network and the feed or location that segment uses.

`WARNING: <segment>/after.py failed` (`core/run.py:262`) means a segment's after-run step (such as advancing the sayings queue) failed; the episode is unaffected.

## Writer

| You see | What it means | What to do |
|---|---|---|
| `Writer adapter 'cloud-api' failed: HTTP <code> from <url>: …` (`core/run.py:230`, `write.py:120`) | The provider refused or failed the request. The provider's own reply follows. | A 401 or 403 usually means a missing or wrong key; a 429 means a rate or quota limit. Read the reply text. |
| The same error with no key set | `cloud-api` doesn't check for a key first. It sends the request without one, and the provider answers with an HTTP error. | Set the key for your provider (`GEMINI_API_KEY`, `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, or `LLM_API_KEY`). See [configuration](configuration.md). The scripts do not read `.env` automatically ([issue #2](https://github.com/joshkaspar/ydm-public/issues/2)). |
| `Request timed out` / HTTP 502 or similar, with a local server | The local server (`llama-server` or similar) crashed, stalled, or ran out of memory, and the writer gave up (the adapter has a 15-minute limit per pass, `core/run.py:225`). | Check the server, not this project. In the author's experience, GPU server instability under sustained load caused this and took a long time to find. |
| `ERROR: no publishable episode produced for <day>` (`core/run.py:345`) | No writer pass produced a script that passed the checks without a fatal problem (see [how it works](how-it-works.md)). The run exits 1. | Read the `check.py status=…` and `- …` lines for each pass. A missing or empty script file means the writer produced nothing (look for a writer error above). "Only N words" means far too short. |
| `check.py status=1 (2 problem(s))` followed by `WARNING: proceeding with minor check warnings` | Not an error. The script has fixable problems but is still publishable (for example, 1,096 words when the range is 1,100 to 2,250, or a digit on a spoken line). | Nothing, unless it happens every day. If episodes keep needing all their passes, change the check or the brief rather than raising `max_passes`; see [how it works](how-it-works.md). |

If a cheaper or smaller model keeps failing the same check, the model is often the problem, not the check. In the author's experience, a local `Qwen4-35B-A3B` model wrote better radio prose for this project than `gemini-3.5-flash-lite` (see the [cloud-api writer README](../adapters/writer/cloud-api/README.md)).

## Voice

`render.py` prints `TTS attempt n/3 failed: …` for each failed try (`core/render.py:115`), waiting 5 and then 10 seconds between tries, and stops after three failures with `TTS failed after retries; giving up on this episode` (`core/render.py:121`). **Look at the first `TTS attempt` line for the reason.** In the author's experience, it is almost always one of these:

| The attempt line says | Cause | What to do |
|---|---|---|
| `GEMINI_API_KEY (or TTS_API_KEY) environment variable is required`, `DEEPGRAM_API_KEY …`, `GOOGLE_TTS_API_KEY …` | The key isn't set in the shell that runs `core/run.py`, or the GitHub Actions secret is missing or misnamed. | Export the key, or fix the secret name. See [configuration](configuration.md). The scripts do not load `.env` automatically ([issue #2](https://github.com/joshkaspar/ydm-public/issues/2)). |
| `HTTP 401` or `403` from a cloud voice | A wrong or expired key. | Replace the key. |
| `HTTP 429` | A rate limit or quota. In the author's experience, an 11-minute episode through `gemini-tts` on Google AI Studio's free tier worked for the first seven or eight chunks, then every try failed with 429. Switching to `google-cloud-tts` rendered the same episode cleanly. | Use a voice with higher limits, or a shorter show. See [configuration](configuration.md) on cloud limits. |
| `Connection refused` or a timeout, with `openai-tts` pointed at a local server | The local voice server is down, out of memory, or too slow for a long chunk (30-minute limit per chunk, `core/render.py:107`). | Check the server. |
| `ptts is not installed`, `kokoro-onnx is not installed` | The package isn't in the active Python environment. | Install it; see [setup](setup.md). |
| `voice adapter produced an empty WAV file` | The adapter ran but wrote no audio. | Read the lines above for the adapter's own error. |

`WARNING: no clean take; keeping take N` and `WARNING: Whisper check unavailable` come from the optional Whisper check: the first means every try had drift and `render.py` kept the least bad take; the second means `render.py` couldn't reach the Whisper server and kept the take unchecked.

## Publishing

| You see | What it means | What to do |
|---|---|---|
| `Publish adapter 'gh-pages-rss' failed: …` (`core/run.py:292`) | The publish script exited with an error; the git or other message follows. | Read the message. A push error usually points to the token or permissions for your fork. See the [gh-pages-rss publish README](../adapters/publish/gh-pages-rss/README.md). |
| `MP3 not found: …` (`publish.py:125`) | The publish step ran for a day that has no MP3 (for example, you passed `--skip-render` on a day you never rendered). | Render first, or add `--skip-publish`. See [commands](commands.md). |

## When it sounds wrong

Most problems in daily use don't appear in the log at all. The run exits 0 and the episode has an odd noise, a pacing problem, a mispronunciation or a missing word. The author listens in the car, then tells a coding agent what they heard (for example, "the story about sea turtles seemed to cut off there" or "weird sounds in the quote again") and the agent works out the cause. You can do the same: say what you heard and in which part of the episode, and ask your agent to compare the script, the log and `core/render.py`.

What to know when you do:

- **The Whisper audio check is off by default.** It only runs when you configure a Whisper server (`whisper_url`). It was tuned for local generative voices that can stop mid-word; cloud voices usually don't need it ([how it works](how-it-works.md)).
- **It can miss things.** In this repo's code, it ignores any difference where Whisper heard a digit (`core/render.py:203`) and checks only the raw take, not the edited one (`core/render.py:226-228`).
- **Things seen in the author's own show** (this repo's code doesn't yet have the fixes): a late-episode cutoff where the check still reported 0 drift because the take ended on a number; and pauses landing just before the last word of a sentence, because the end time of the final word was reported slightly early.
- **Re-voice without re-writing:** `python3 core/run.py --day YYYY-MM-DD --skip-write --skip-publish`, then listen. See [commands](commands.md).
