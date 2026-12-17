# How an episode gets made

Every run of `core/run.py` makes one episode, for one day. It takes the show described in your `show.yaml` (normally `my/show.yaml`) through six steps:

1. **Fetch.** Each segment gathers today's material.
2. **Write.** Your writer adapter turns that material into one script.
3. **Check.** Automatic checks read the script. If they find problems, the writer tries again.
4. **Update state.** Segments record what they used, so they don't repeat themselves.
5. **Voice and master.** Your voice adapter reads the script aloud, and `core/render.py` assembles and masters the MP3.
6. **Publish.** Your publish adapter adds the episode to your feed.

Everything for a day lives in your show folder, the folder that holds `show.yaml`:

- `episodes/YYYY-MM-DD.txt` is the script.
- `episodes/YYYY-MM-DD.mp3` is the audio.
- `state/` holds what segments remember between days.

## 1. Fetch

Segments run one at a time, in the order `show.yaml` lists them. If a segment has a `fetch.py`, it runs with that segment's `config:` block and returns the text the writer will see. Examples are news headlines from your feeds, the forecast, or an almanac story.

If a fetch fails or takes more than 2 minutes, the run doesn't stop. The writer gets `(data unavailable today)` for that segment, and the rest of the episode goes ahead (`core/run.py:91`). An optional segment can then be left out of the episode. Some segments also have their own fallback source: `almanac`, for example, uses The Writer's Almanac when Wikipedia's On This Day isn't available. So far, those fallbacks have covered every failure in practice. The "unavailable" path hasn't been needed.

`--dry-run` stops after this step and prints what the writer would get (see [the setup guide](setup.md#check-that-it-works)).

## 2. Write

The writer gets two texts:

- **The brief** is the same every day. It sets the rules for writing for the ear and the length in words. It then gives each segment's own instructions (its `brief.md`), in show order. Each segment's instructions include its word range, and whether it may be left out on a day with nothing worth saying.
- **The daily prompt** has today's date, your show's exact opening and sign-off lines, and each segment's fetched material. It ends with a short summary of the last seven days' episodes, so the writer avoids repeating a story unless something new has happened.

The writer adapter (`adapters/writer/<name>/write.py`) saves the script as `episodes/YYYY-MM-DD.txt`. In the script, a line holding only `===` separates sections, and a line holding only `...` marks a short pause.

## 3. Check, and rewrite if needed

Nobody edits the script before it airs, so after each draft `core/check.py` reads it the way an editor would. Each problem it finds is either **minor** (worth another pass, but publishable) or **fatal** (not publishable).

**Rules every show shares:**

- The first line is `Title: <weekday>, <Month> <day>: <headline>` (minor).
- The length is within `show.words`. A script under 45% of the minimum is fatal, and any other miss is minor. So is a missing or empty script.
- The number of sections matches your segments, allowing for optional segments being left out (minor).
- No spoken line holds digits, a URL, symbols or markdown (`$ % & # / @ * _` and the like), a list or quote marker, a `Speaker` label (unless `multi_speaker: true`), or a stage direction such as `(pause)` or `[laughs]` (minor).
- The script includes your show's opening words exactly, and ends with its sign-off exactly (minor).

**Checks of individual segments** (each segment's `check.py`):

- **`news`** looks in the section with the most `...` pause lines. It needs at least three of them, one before each story. Each story of 45 words or more must name its source, which the check recognizes by a reporting phrase ("reports", "according to", "told"…) or the name of a known outlet (BBC, NPR, Ars Technica, Kagi and a few more). A source named anywhere in the story counts. A last part about the weather, which can close the news section, is exempt. One limit: a story attributed only by an outlet missing from that list, such as "The Atlantic has a piece on…", is flagged even though it names its source ([issue #1](https://github.com/joshkaspar/ydm-public/issues/1)).
- **`sayings`** checks that exactly one of the sayings offered today is quoted word for word, in double quotation marks on its own line, with a `...` line before and after it.

Every segment check today reports minor problems only. A failed news source check sends the script back for a rewrite; it never stops an episode.

The writer is also told to use only the material its segments fetched, and to name the outlets when several feeds carry the same story. Those rules are in the brief, not checked by code, and nothing checks facts against the web.

After each check, the result is one of three outcomes:

| Result | What happens |
|---|---|
| Clean | The script is used. |
| Minor problems | The writer gets another pass, with the list of problems. If it's out of passes, the episode goes ahead with a warning. |
| Not publishable (for example, far too short, or missing) | The writer gets another pass. If it's out of passes, the run stops and no episode is made for that day. |

`max_passes` under your writer settings sets the number of passes (default 3). Each pass is another call to the writer, so it costs time and, with a cloud API, tokens. If episodes regularly need every pass, don't raise it much higher. Find out what keeps sending scripts back and fix that, or adjust the check if it's flagging something that's fine (see [issue #1](https://github.com/joshkaspar/ydm-public/issues/1) for one known case).

## 4. Update state

Once there is a usable script, each segment with an `after.py` records what it used, in `state/`. Today only `sayings` has one: it moves the saying it quoted to its used list, so it isn't picked again. If an `after.py` fails, the run prints a warning and goes on.

## 5. Voice and master

`core/render.py` splits the script at the `===` and `...` lines. It sends each piece to your voice adapter (`adapters/voice/<name>/synthesize.py`), then puts the episode together:

- **Pauses:** 1.1 seconds at each `...` (`pause:` in the voice settings).
- **Music:** with `music: intro_outro` (the default), a short theme plays at the start, between sections and at the end. If your show folder has a `theme.mp3`, that is used as the theme. Without one, a soft generated chord plays. With `music: none`, sections are separated by 1.6 seconds of silence (`section_pause:`).
- **Mastering:** with `mastering: broadcast` (the default), the audio is cleaned with EQ and normalized to −16 LUFS, a standard podcast loudness. It's then encoded as a 96 kbps mono MP3, with the title, show name and date as tags.

If the voice adapter fails, the piece is tried again (`retries:`, default 1). If it still fails, the run stops without publishing.

### Optional: checking the audio against the script

Voice models make mistakes like any other AI model: they skip words, repeat them, invent them, or stop early. Like the script, the audio has no human editor. The optional audio check catches these mistakes before they reach your feed. It is tuned mainly for expressive, non-deterministic local TTS models whose takes vary on retry; deterministic and cloud engines (`google-cloud-tts`, `deepgram-aura`, `phonon-31m`, `kokoro-onnx`) generally don't need it. It's off by default. To turn it on, set `whisper_url:` in the voice settings, or the `WHISPER_URL` environment variable, to a Whisper transcription server that takes OpenAI-style `audio/transcriptions` requests. A local server works well, and it can run alongside a local writer model.

With it on, each piece of audio is transcribed and compared word by word with the script. A take is redone if:

- it has a stretch of differing words as long as `max_drift:` (default 6) or a third of the piece, whichever is shorter (at least 2). Differences where the transcript wrote digits are ignored.
- or it ends mid-word.

The transcript’s timing is also used to cut any sound more than a second after the last spoken word. The check runs on each take before that cut and before the trimming and fades that follow, so the edited audio itself isn't checked again. Each piece gets up to `retries:` + 1 takes, plus 2 more for pieces under 40 words, and the cleanest is kept. If the Whisper server can't be reached, the run prints a warning and keeps the take unchecked.

## 6. Publish

Your publish adapter (`adapters/publish/<name>/publish.py`) gets the MP3, the script and the episode's title, date and length. The default, `gh-pages-rss`, adds the episode to `feed.xml` on your `gh-pages` branch, which GitHub Pages serves to your podcast app. If `show.yaml` names no publish adapter, this step is skipped. `--skip-publish` skips it for one run.

When the daily GitHub Actions workflow runs the show, it then commits the day's script and the sayings state back to your fork. The next morning's run sees them there, so it can avoid repeats and keep track of the sayings it has used.
