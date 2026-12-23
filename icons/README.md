# Your Daily Me: icon, user-icon rule and banner

One design, in the **Dawn** palette (night giving way to morning): **a sun
rising from behind layered waves.** Each module of a show is one wave, in
that module's colour. The project icon is the same design built from all five
module kinds.

![banner](banner/banner.png)

## Make your show's cover

Your show's cover is the same design, drawn from your own segment lineup:
one wave per segment, in the order they play, in the palette set by
`show.cover_palette` in `my/show.yaml` (default `dawn`). It's made once: the
daily workflow draws `my/cover.png` on its first run, when there is no cover
yet, and commits it. The feed uses `my/cover.png` first, then `my/cover.jpg`,
then the stock cover in `icons/your-daily-me/cover/` (`publish.py`).

**It stays the same when you change your show**, so podcast apps keep showing
the cover you know. To get a new one after you add, remove or reorder segments,
or pick another palette:

- **In the cloud:** delete `my/cover.png` from your fork. The next run draws a
  new one from your current `my/show.yaml` and commits it.
- **On your machine:** run `python3 icons/cover_from_show.py`. It reads
  `my/show.yaml` and overwrites `my/cover.png`.

To control every detail, call the generator directly:

```bash
python3 icons/ydm_icon.py icon --palette nord \
  --modules news:1150,weather:125,almanac:250,sayings:50 \
  --bleed --size 3000 --png my/cover.png
```

- `--modules` lists your segments in episode order. Add `:words` to give a
  segment's weight (its words per episode); without it the midpoint of the
  segment's usual length is used.
- `--palette` takes a preset name (see [the palettes](#the-dawn-palette)) or
  your own JSON file. `icons/preview/terminal-palettes.png` shows them side by side.
- PNG output needs Pillow, which `pip install -r requirements.txt` installs.
  The feed ignores SVG covers, so a `--svg my/cover.svg` cover alone leaves the
  show on the stock cover.
- `python3 icons/ydm_icon.py report --modules ...` prints the colours and checks
  the result (contrast, distinct waves, sun brightest). It exits 1 on a problem.

The rest of this page is how the icon is drawn, for choosing between palettes
and for contributors.

## The rule for user icons

A show's icon is generated from its **palette** and its **ordered module list**
(the segments in your `show.yaml`, as you pass them to `--modules`), never from a
day's episode, so it does not change each morning.

| Part | Rule |
|---|---|
| Fixed | Rounded-square container, the sun (same size and place, always), the wavy layers. The silhouette never changes. |
| One wave per module | In episode order, **first module nearest the sun**, last at the bottom. Thin gaps in the gap colour separate the waves. |
| Colour | Each module kind has a fixed palette slot: **news, weather, almanac (story), your interests (watchlist), quote (sayings)**, plus a spare slot for any other kind and for the merged wave. The banner uses the same slots, so it works as a key. |
| Repeated kind | The first keeps the slot colour; the 2nd is toned darker (toward the background), the 3rd lighter (toward the sun), then smaller steps each way. Up to three of a kind stay distinct (except three quotes); `report` flags anything closer. |
| Thickness | Scaled sublinearly (`words^0.4`) from each module's runtime share so long segments don't crowd short ones, with a **minimum of 13%** of the wave area. The first version was linear, and the news segment crowded out the others, worse once a show had five or six waves; the exponent keeps thickness in proportion to length while every colour stays visible at any module count. Give a weight as `kind:words` (`news:1150`); without one, the midpoint of the segment's `default_words` is used. |
| Maximum | **Five waves.** With more modules, the first four stay and all the rest merge into ONE last wave (their weights add, spare colour). |
| Sun | The palette's `sun` colour, never varies. It sits low, **rising from behind the top wave**: about its bottom third is hidden by the wave (in the full icon, the small variant and the banner tile alike). It must be the brightest colour in the image. |
| Checks | Every wave holds **at least 3:1** against the background and the banner tile (lightness moves if needed, hue kept); every pair of wave colours and the sun stay **at least 15 apart (CIE76 ΔE)**, so they stay distinct at 64 px; the sun is the brightest. `report` prints all of it and exits 1 on a problem. |
| Below 32 px | A **simplified variant**: bigger sun plus the **three heaviest modules** (two if the show has two), equal thickness, wider gaps. Used for 16, 22 and 24 px; 32 px and up use the full icon. |
| No text | The icon contains no text. |

### The Dawn palette

| Key | Colour | Used for |
|---|---|---|
| `bg` | `#23264A` deep indigo | icon background, everywhere (also the tile in the banner) |
| `page` | `#1B1D3A` | banner page, darker so the icon tile stands out |
| `tile` | `#2C3058` | stage box fill in the banner (one step lighter); contrast is also checked against it |
| `gap` | `#23264A` | thin gaps between waves |
| `sun` | `#FFE6A8` | the sun |
| `text` | `#F3EAD9` | title and "Here's your morning." |
| `label` | `#B8B3CC` | ribbon and stage labels |
| `box_edge` | `#5A5F8C` | stage box outline |
| `shadow` | `#12142A` | tile shadow |
| `glow` | `#1B1D3A` -> `#3A2F55` | optional banner gradient (`--glow`), not used |
| `accents` | news `#F28B82` rose, weather `#8EC5E8` sky, almanac `#B9A3E3` lavender, interests `#F6A65B` apricot, quote `#E9B949` gold, spare `#7FD1AE` mint | the waves and ribbons |

Built-in presets in `PALETTES` (`icons/ydm_icon.py`):
`dawn` (default), `dracula`, `nord`, `catppuccin-mocha`, `gruvbox`,
`tokyo-night`, `solarized`, `dark-modern`, `risograph`, `tomorrow-night`,
`chinese-colors`, `rose-pine-dawn` (light), and `one-dark`. You can also pass a
custom JSON file with the same keys to `--palette` (`bg`, `sun` and `accents`
are required; the rest fall back to sensible values).

### Palette import rules (for terminal themes & custom presets)

When porting an existing theme (e.g. Dracula, Nord, Catppuccin, Gruvbox) into a
palette preset:

1. **Lead with the theme's signature accent in slot 0 (`news`).** Because `news`
   is typically the widest wave, slot 0 sets the whole icon's visual identity.
   Do not force every theme into Dawn's warm-red-first order (e.g. Nord should
   lead with Frost blue `#81A1C1`, Dracula with purple `#BD93F9`, Catppuccin
   Mocha with mauve `#CBA6F7`).
2. **Order the remaining 5 slots for neighbor separation and recognizability.**
   Every pair of wave colours (and every wave vs. `sun`) must stay **≥ 15 CIE76
   ΔE** apart so bands stay distinct at 64 px.
3. **Hold contrast ≥ 3:1** for every accent against both `bg` and `tile`
   (prefer native theme colours that pass without nudging).
4. **Keep `sun` the brightest colour in the palette** (higher luminance than
   every wave accent). Verify every new preset with `ydm_icon.py report`.

## Other commands (contributors)

```bash
python3 icons/ydm_icon.py icon   --modules news:1150,weather:125,almanac:250,sayings:50 --svg icon.svg --png icon.png --size 512
python3 icons/ydm_icon.py icon   --modules news,weather,almanac --small --svg small.svg
python3 icons/ydm_icon.py icon   --modules news,almanac --bleed --png cover.png --size 3000   # full-bleed podcast cover
python3 icons/ydm_icon.py report --modules news,almanac,almanac                              # colours + checks
python3 icons/ydm_icon.py banner --svg banner.svg [--wide] [--glow] [--box tile80|dim70]
python3 icons/build_set.py                         # the full project icon set into icons/your-daily-me/
python3 icons/make_renders.py                      # test configurations + checks into icons/renders/
```

The SVG generator uses only the Python standard library; Pillow is needed for
PNG, `.ico`/`.icns` and the renders. The SVG and the PNG come from the same
geometry, so they match.

## Test renders (`renders/`)

`renders/test-configs.png` shows the three at 256 and 64 px; `renders/size-check.png`
shows 64/32 px full, 32/24/16 px small and 16 px enlarged. Each config has
`*-dawn.svg`, `*-dawn-small.svg` and `*-dawn.png`; `renders/checks.txt` has the
contrast, distinctness and sun checks (all pass).

| Config | Modules | What it tests |
|---|---|---|
| `typical` | news, weather, almanac, quote | proportional thickness: news is wide, the rest sit at the minimum |
| `story-only` | almanac, almanac, quote | no news; a repeated kind toned apart |
| `overloaded-8` | news, weather, almanac, interests x3, quote, almanac | merge rule: 4 waves + 1 merged "rest" wave in the spare colour |

## Banner (`banner/`)

`banner.png` (1280 x 640, also the GitHub social preview) and `banner-wide.png`
(1280 x 320, for the top of the README), each with its `.svg`.

- Each module is a **labelled ribbon** (news, weather, almanac, your interests,
  quote) entering at the left; the labelled ribbons are the sources. All
  ribbons have the same width (11 px; 8 px in the wide crop). In the wide crop
  the labels are 24 px apart.
- The stages (Writer, Checker, Voice) are boxes **in front of** the ribbons,
  sized to the bundle plus the label and 16 px of padding, filled with `tile`
  (`#2C3058`) at 80% with a thin `box_edge` outline, so the ribbons inside read
  as dimmed rather than muddy (`--box dim70`, `bg` at 70%, is the alternative).
  Colour never means a stage.
- After the Voice box the ribbons grow together to one shared width at the
  tile: halfway between their width and the icon's average band thickness at
  that scale, reduced until they fit with at least 3 px between them (15.7 px
  in the main banner, 9.1 px in the wide crop).
- The **icon tile** at the right is the standalone icon itself, inlined
  unchanged (same geometry and colours, bands to the bottom), with a soft
  `shadow`. It sits on top of the ribbons: they slide under its left edge and
  end hidden beneath it.
- Because the lower waves meet the tile's left edge only in the rounded corner,
  the ribbons do not aim at their own band's centre: they are **spread evenly**
  down the straight part of the edge, from the top wave's upper edge to where
  the corner begins, in wave order. No ribbon shows past the tile's corners;
  the generator refuses a layout that would.
- Background: flat `page` (`#1B1D3A`), one step darker than the icon so the tile
  separates from it. On it the title and tagline are 13.7:1, the ribbon labels
  8.1:1 (6.6:1 inside a box), the ribbons at least 6.9:1. (The `--glow`
  gradient was tried and left off.)

The SVG uses `<text>` with a font stack (`Ubuntu Sans`, Segoe UI, Helvetica
Neue, Arial); the PNGs were rendered from the SVG in a browser. To redo a
PNG: `python3 icons/ydm_icon.py banner --svg icons/banner/banner.svg`, open
`icons/banner/view-main.html` (or `view-wide.html`) in a
browser with the window sized 1280 x 640 (1280 x 320) at 100% zoom, and
screenshot the page.

## The project icon set (`your-daily-me/`)

Built by `build_set.py` from the Dawn palette and
`news:400,weather:160,almanac:300,watchlist:220,sayings:120`:
`icon-1024.png`, `icon.svg`, `icon-small.svg`, `cover/cover-3000.png`,
`windows/*.ico`, `macos/*.icns`, `linux/hicolor/...` + `.desktop`, and `web/`
(favicons, apple-touch icon, maskable icon, manifest, `head.html`). 16/22/24 px
files use the small variant.

Wiring for this repo:

- **GitHub:** repo avatar = `your-daily-me/icon-1024.png`; Settings > Social
  preview = `banner/banner.png`; README top = `![](icons/banner/banner-wide.png)`.
- **Podcast feed:** `your-daily-me/cover/cover-3000.png` is already the stock
  cover that `publish.py` falls back to; a show's own cover is
  `ydm_icon.py icon --bleed --size 3000` with its palette and modules (above).
- **Web page / gh-pages:** paste `web/head.html` into `<head>`, copy `web/` to the site root.
- **Linux:** copy `linux/hicolor/` to `~/.local/share/icons/` and the `.desktop` to `~/.local/share/applications/`.

## Notes

- The renders and set can be regenerated at any time; nothing here is read by the show.
