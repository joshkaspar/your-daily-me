# Commands and flags

Four scripts in `core/` run from the repository root. In day-to-day use you will mostly run `run.py`; the others are for checking and for redoing one step. Your coding agent can run any of them for you.

| Script | What it does | Typical use |
|---|---|---|
| `core/run.py` | The whole pipeline for one day: fetch, write, check, voice, master, publish | Making an episode; `--dry-run` to test your setup |
| `core/check.py` | Checks one script and prints its problems | Tuning a brief or a check |
| `core/render.py` | Voices one script into an MP3 | Redoing the audio |
| `core/validate.py` | Checks the segment and adapter folders | Before opening a pull request |

Every script that reads your show takes `--config`, which defaults to `my/show.yaml`. Use `--config my.example/show.yaml` to try the project before you have a `my/` folder.

## `core/run.py`

```
python3 core/run.py [--config my/show.yaml] [--day YYYY-MM-DD]
                    [--dry-run] [--skip-write] [--skip-render] [--skip-publish]
```

| Flag | What it does |
|---|---|
| `--config PATH` | The show file to use. The folder holding it is your show folder, where `episodes/` and `state/` are created. |
| `--day YYYY-MM-DD` | The date of the episode. Defaults to today's date on the machine running it (on GitHub Actions that is UTC). It names the files (`episodes/<day>.txt` and `.mp3`) and sets the date the writer is told. |
| `--dry-run` | Fetches every segment, then prints the start of the composed brief (first 1,500 characters) and of the day's prompt (first 2,500) and stops. Nothing is written, voiced or published, and no writer is called. It needs network access, because the fetches run first. |
| `--skip-write` | Skips the writer, the checks and each segment's after-run step. Use it with a script that already exists for that day. |
| `--skip-render` | Skips voicing and mastering, so no MP3 is made. |
| `--skip-publish` | Skips the publish adapter, so nothing reaches your feed. |

The exit code is 0 on success and 1 if no publishable script came out of the writer passes (`core/run.py:346`). Errors in an adapter stop the run with a message; see [troubleshooting](troubleshooting.md).

### Common combinations

- **Check your setup:** `--dry-run`.
- **Redo the audio from a script you already have** (after a voice glitch, or to try another voice or the mastering): `--day YYYY-MM-DD --skip-write`. Add `--skip-publish` to listen to the MP3 before it reaches your feed.
- **Try a writer model or a brief change without spending time on audio:** `--skip-render --skip-publish`. You get the checked script in `episodes/<day>.txt`. Nothing is voiced or published.
- **Try a new voice or mastering change end to end, without touching your feed:** `--skip-publish`.

### What `--day` is for, and what it isn't

`--day` is for redoing or republishing a script you already have, for running yesterday's or today's show when midnight UTC falls in an awkward place, and for offline test runs. It does **not** recreate an old episode from scratch. Reading the code:

- **A full run overwrites** `episodes/<day>.txt` and `.mp3` if they exist. `run.py` does not skip a day that is already done.
- **News and watchlist** read the live feeds relative to the current time (`segments/news/fetch.py:118`, `segments/watchlist/fetch.py:106`), so an old `--day` gets today's headlines under an old date.
- **Weather** asks for the forecast starting on the date you pass (`segments/weather/fetch.py:67`). Whether the weather service answers for an old date isn't something this repo confirms. If the fetch fails, the writer is told the data is unavailable and the segment is left out.
- **Other segments' side effects still happen**: the writer is shown the previous seven days' scripts from `episodes/` (`core/run.py:41`), and a segment's after-run step such as `sayings` rewrites its queue file in your show folder. `--skip-write` skips those after-run steps.

## `core/check.py`

```
python3 core/check.py EPISODE.txt --day YYYY-MM-DD [--config my/show.yaml] [--meta-file meta.json]
```

Checks one script the way `run.py` does after each writer pass, and prints one problem per line. `--day` is required. The exit code says what to do next:

| Exit code | Meaning |
|---|---|
| 0 | Clean |
| 1 | Fixable problems: worth another pass, still publishable |
| 2 | Fatal: missing file, empty, or far too short |

`--meta-file` is an optional JSON file of the extra facts each segment's fetch step returned, keyed by segment name. `run.py` passes these along in memory and never writes such a file, so run by hand without `--meta-file`, the checks that depend on them see none. Segments that use this extra data may report problems that wouldn't appear in a real run, or miss some that would.

## `core/render.py`

```
python3 core/render.py EPISODE.txt OUT.mp3 [--config my/show.yaml]
```

Voices one script with the voice adapter in your show file and writes the MP3. It needs `ffmpeg` and your voice adapter's keys or packages, and it runs the optional Whisper audio check if you configured one. It does not publish. Unlike `run.py`, it writes the MP3 wherever you say and does not use `--day`.

## `core/validate.py`

```
python3 core/validate.py [--update-catalog]
```

Checks that `core/`, every segment folder and every adapter folder follow the rules in `segments/AGENTS.md` and `adapters/AGENTS.md`. It prints `Validation OK: ...` or a list of what failed, and exits 1 on failure. It does not read `my/show.yaml`; to check your own show config, use `run.py --dry-run`. It runs segment fetches against built-in sample data, so it works offline. `--update-catalog` also rewrites the tables between `<!-- CATALOG:START -->` and `<!-- CATALOG:END -->` in `README.md`; contributors run it before a pull request, and CI runs `validate.py` without it.
