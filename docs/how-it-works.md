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

![Diagram: show.yaml runs through fetch, write, check with rewrite passes, update state, voice and master, and publish, into episode files and feed.xml](assets/pipeline.svg)

## 1. Fetch

Segments run one at a time, in the order `show.yaml` lists them. If a segment has a `fetch.py`, it runs with that segment's `config:` block and returns the text the writer will see, such as news headlines from your feeds, the forecast, or an almanac story.

How the run handles a fetch that goes wrong:

| What happens | Result |
|---|---|
| The fetch fails | The run prints a `WARNING:` and goes on. The writer gets `(data unavailable today)` for that segment (`core/run.py:94`) and can leave out an optional segment. |
| The fetch runs longer than 2 minutes | The whole run stops with an error, and no episode is made that day (`core/run.py:90`). |
| The fetch prints something that isn't valid JSON | The run prints a `WARNING:` and passes that raw output to the writer as the segment's material (`core/run.py:101`). |

Some segments also define their own fallback source: `almanac`, for example, falls back to The Writer's Almanac when Wikipedia's On This Day is unavailable. In practice, those fallbacks have covered every failure so far, leaving the "unavailable" path unused.

`--dry-run` stops after this step and prints what the writer would get (see [check that it works](setup.md#check-that-it-works) in the setup guide).

## 2. Write

The writer gets two texts:

- **The brief** stays the same every day. It sets the rules for writing for the ear and the length in words, then appends each segment's `brief.md` in show order with its word range and whether the writer may leave it out on a day with nothing worth saying.
- **The daily prompt** has today's date, your show's exact opening and sign-off lines, and each segment's fetched material. It ends with the last seven days' episodes, so the writer avoids repeating a story unless something new has happened. For each earlier episode it lists the title and the first 30 words of each story in the episode's first section (`core/run.py:57-63`), so it guards against repeats in that section only, usually the news.

The writer adapter (`adapters/writer/<name>/write.py`) saves the script as `episodes/YYYY-MM-DD.txt`. If the writer fails, or takes longer than 15 minutes on one pass, the run stops without making an episode (`core/run.py:229-234`). In the script, a line holding only `===` separates sections, and a line holding only `...` marks a short pause.

## 3. Check, and rewrite if needed

Nobody edits the script before it airs, so after each draft `core/check.py` reads it the way an editor would. Each problem it finds is either **minor** (worth another pass, but publishable) or **fatal** (not publishable).

**Rules every show shares:**

- The first line is `Title: <weekday>, <Month> <day>: <headline>` (minor).
- The length is within `show.words`. A missing or empty script, or one under 45% of the minimum, is fatal; any other length miss is minor.
- The number of sections matches your segments, allowing for omitted optional segments (minor). When there are too many and a segment is set to `merge_with_previous`, the problem tells the writer not to put `===` before that segment.
- No spoken line holds digits, a URL, symbols or markdown (`$ % & # / @ * _` and the like), a list or quote marker, a `Speaker` label (unless `multi_speaker: true`), or a stage direction such as `(pause)` or `[laughs]` (minor).
- The script includes your show's opening words exactly, and ends with its sign-off exactly (minor).

**Checks of individual segments** (each segment's `check.py`):

- **`news`** looks in the section with the most `...` pause lines and requires at least three, one before each story. Each story of 45 words or more must name its source. The check recognizes a reporting phrase ("reports", "according to", "told"…), a built-in list of outlets (BBC, NPR, Ars Technica, Kagi and a few more), and the outlets from your own feeds: each feed's title, and the name in its web address (`wired` from `www.wired.com`). For an outlet it still misses, add the name to `extra_sources` in the news `config:`. A source named anywhere in the story counts, and a closing weather part at the end of the news section is exempt.
- **`weather`**, when it is set to `merge_with_previous` (the default), flags a short forecast that the writer put in its own `===` section instead of closing the previous one after a `...` line.
- **`sayings`** checks that the script quotes exactly one of today's offered sayings word for word, in double quotation marks on its own line, with a `...` line before and after it. It also flags a lead-in that gives the saying away, by repeating a three-word phrase from it or two of its key words.

Every segment check today reports minor problems only. A failed news source check sends the script back for a rewrite; it never stops an episode.

The brief also tells the writer to use only the material its segments fetched and to name the outlets when several feeds carry the same story. No code checks those two rules, and nothing checks facts against the web.

Each check produces one of three results:

| Result | What happens |
|---|---|
| Clean | The episode goes ahead with this script. |
| Minor problems | The writer gets another pass, with the list of problems. If it's out of passes, the episode goes ahead with a warning. |
| Not publishable (for example, far too short, or missing) | The writer gets another pass. If it's out of passes, the run stops without making an episode for that day. |

`max_passes` under your writer settings sets the number of passes (default 3). Each pass is another call to the writer, so it costs time and, with a cloud API, tokens. If episodes regularly need every pass, don't raise it much higher. Find out what keeps sending scripts back and fix that, or adjust the check if it's flagging something that's fine.

## 4. Update state

Once the run has a usable script, each segment with an `after.py` records what it used in `state/`. Today only `sayings` has one: it moves the quoted saying to its used list so future runs don't pick it again. If an `after.py` fails, the run prints a warning and goes on.

## 5. Voice and master

`core/render.py` splits the script at the `===` and `...` lines. It sends each piece to your voice adapter (`adapters/voice/<name>/synthesize.py`), then puts the episode together:

- **Pauses:** 1.1 seconds at each `...` (`pause:` in the voice settings).
- **Music:** with `music: intro_outro` (the default), a short theme plays at the start, between sections and at the end, using `theme.mp3` from your show folder if present or a soft generated chord otherwise. With `music: none`, 1.6 seconds of silence (`section_pause:`) separates sections.
- **Mastering:** with `mastering: broadcast` (the default), `core/render.py` cleans the audio with EQ, normalizes it to −16 LUFS (a standard podcast loudness), and encodes a 96 kbps mono MP3 tagged with the title, show name and date.

If the voice adapter fails, `core/render.py` tries the piece up to three times (waiting a few seconds between tries). If it still fails, the run stops without publishing. The `retries:` setting is separate: it only adds extra takes for the Whisper check below.

### Optional: checking the audio against the script

Voice models make mistakes like any other AI model: they skip words, repeat them, invent them, or stop early. Like the script, the audio has no human editor, so an optional audio check catches these mistakes before they reach your feed. The check targets expressive, non-deterministic local TTS models whose takes vary on retry; deterministic and cloud engines (`google-cloud-tts`, `deepgram-aura`, `phonon-31m`, `kokoro-onnx`) generally don't need it.

The check is off by default. To turn it on, set `whisper_url:` in the voice settings, or the `WHISPER_URL` environment variable, to a Whisper transcription server that accepts OpenAI-style `audio/transcriptions` requests. A local server works well and can run alongside a local writer model.

With the check on, `core/render.py` transcribes each piece of audio and compares it word by word with the script. It redoes a take that:

- has a stretch of differing words as long as `max_drift:` (default 6) or a third of the piece, whichever is shorter (at least 2). A difference counts as a match when it is only a number written two ways: every script word in it is a number word ("eighteen thirty") and the transcript wrote digits ("1830").
- ends mid-word.

`core/render.py` also uses the transcript's timing to cut any sound more than a second after the last spoken word. The check runs on each raw take before that cut, trimming and fades, without re-checking the edited audio. Each piece gets up to `retries:` + 1 takes (plus 2 more for pieces under 40 words), and `core/render.py` keeps the cleanest take. If the Whisper server is unreachable, the run prints a warning and keeps the take unchecked.

## 6. Publish

Your publish adapter (`adapters/publish/<name>/publish.py`) gets the MP3, the script and the episode's title, date and length. The default, `gh-pages-rss`, adds the episode to `feed.xml` on your `gh-pages` branch, which GitHub Pages serves to your podcast app. If `show.yaml` names no publish adapter, `core/run.py` skips this step; `--skip-publish` skips it for one run.

If the publisher fails, or takes longer than 5 minutes, the run stops with an error (`core/run.py:291-296`). By then the script and MP3 are already in `episodes/`, and the segments have already updated `state/`.

When the daily GitHub Actions workflow runs the show, it then commits the day's script and the sayings state back to your fork. The next morning's run sees them there, so it can avoid repeats and keep track of the sayings it has used.
