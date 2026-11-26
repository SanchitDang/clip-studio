# The spec files

## shorts.json

One file per source video, at `jobs/<id>/shorts.json`. The job folder must also hold `audio.wav` (16 kHz mono) whose timeline matches the `source` video exactly, because captions are transcribed from it. `fetch.py sections` and `fetch.py audio` keep the two in step.

### Top level

| Field | Meaning |
|---|---|
| `source` | Absolute path of the video to cut from. On Windows write it with forward slashes (`C:/clips/media/raw/x.mp4`) or doubled backslashes; a single backslash is an escape in JSON. |
| `source_title`, `source_channel`, `source_url` | Recorded in each short's `.json` and shown on the dashboard. |
| `folder` | Output folder under `media/`. Use lowercase words joined by hyphens. |
| `cam` | Facecam box `[x, y, w, h]` in source pixels, the default for every short. Required for the `split` layout. |
| `layout` | Default layout for every short: `split`, `full` or `zoom`. Set `zoom` here for a source with no facecam. |
| `lang` | Whisper language code for captions. Default `en`. |
| `progress` | `false` turns off the progress bar for the whole file. Default on. |
| `voice` | Voiceover settings for every short: `{"name": "am_michael", "speed": 1.1, "gain": 4, "duck": 12}`. `name` is a Kokoro voice (`voice.py --voices`), `gain` is dB added to the narration, `duck` is how hard the game audio is pushed down under it (compressor ratio). A short or a segment can override any of them with its own `voice`. |
| `note` | Free text for whoever reads the file next, for example how a joined source was built. |
| `shorts` | The list of shorts. Their order sets the number prefix of the output files, so add new shorts at the end. |

### Each short

| Field | Meaning |
|---|---|
| `slug` | File name stem and dashboard anchor. Unique within the project. |
| `title` | Title box text, shown for the whole short. `|` starts a second line. |
| `topic` | Dashboard section, for example "Funny reactions". Any text; sections appear in the order of `topics.txt` in the project root when that file exists. |
| `format` | "Single moment", "Top 5 / list" or "Themed compilation". Shown as a tag and used as a filter. |
| `layout` | `split` (default), `full` or `zoom`. See below. |
| `cam` | Overrides the top-level facecam box for this short. |
| `progress` | `false` turns off the progress bar for this short. |
| `segments` | One or more pieces, joined in order. |
| `post` | Post text: `youtube` `{title, description}`, `instagram` `{caption}`, `tiktok` `{caption}`, `credit`, and optional `note`. A `note` is shown as a warning on the dashboard; use it for anything that needs an explicit yes before posting. |

### Each segment

| Field | Meaning |
|---|---|
| `s`, `e` | Start and end in seconds of the `source` video. |
| `label` | Small yellow line under the facecam for this segment. |
| `layout`, `cam` | Override the short's layout or facecam box for this segment. |
| `x` | `zoom` layout only: left edge of the 1080-wide crop in the frame scaled to 960 high. Leave out to centre. To put a source pixel column at the left edge, `x` = that column x 960 / source height (x 0.889 for a 1080p source, x 1.333 for 720p). The crop shows 1080 scaled pixels, which is 1215 source pixels of a 1080p frame or 810 of a 720p frame. |
| `fix` | Caption corrections: `{"heard": "said"}`. Keys are lowercase with `.,!?` stripped. An empty string drops the word. A key changes every occurrence in the segment, so to fix one of two identical words edit the cached word file instead. |
| `nocap` | Ranges with no captions, in segment seconds: `[[2.0, 5.5]]`. |
| `vo` | Our own narration for this segment, spoken by a local text-to-speech model (`voice.py`). Its words become the captions, timed from the generated audio, and the game audio ducks under it. The renderer warns when the line runs past the segment end. |
| `vo_say` | Optional spelling for the voice when the caption should read differently: `"vo": "... GTA 6 ..."` with `"vo_say": "... G T A six ..."`, or `K9` said as `K nine`. |
| `vo_at` | Seconds into the segment where the narration starts. Default 0. Use it to land a line on the moment it describes. |
| `vo_keep_caps` | `true` keeps the game's own captions before and after the narration (dialogue that plays once the voice stops). Off by default, so only the narration is captioned. |
| `blur` | Blur boxes in source pixels: `[x, y, w, h]` for the whole segment, or `[x, y, w, h, t0, t1]` for part of it (segment seconds). |

### Layouts

- **`split`** — facecam on top, a centre crop of the game below. Needs a `cam` box. Use for anything with a face.
- **`full`** — the whole frame, full width, over a blurred copy of itself. Use when the facecam is full screen or the action spans the frame.
- **`zoom`** — a 1080-wide crop of the frame scaled to 960 high, no separate facecam. Use for sources with no facecam, or with an avatar baked into the game picture (set `x` so the avatar stays in the crop).

### Fixing captions

Captions come from a fresh transcription of each segment, cached as `jobs/<id>/compile/w_<s>_<e>.json` (two decimals, for example `w_18.00_22.20.json`): a list of `{"w": word, "s": start, "e": end}` in segment seconds.

- One or two wrong words: use `fix`.
- Garbled, missing or badly timed lines: rewrite the cache file by hand and re-render. Take the timings from `tx.py bounds <job> <s> <e>`, which shows where each run of sound starts and stops (subtract the segment's `s` to get segment seconds). An empty list `[]` gives a segment with no captions.
- The renderer spreads words that whisper stamped on one instant across the gap to the next word, so every word shows. It cannot recover a line whisper did not hear at all.
- Changing `s` or `e` makes a new cache file, so hand edits to the old one are lost. Settle the cut points first.

### Example

```json
{
 "source": "/Users/me/clips/media/raw/speed-first-day-sections.mp4",
 "source_title": "PLAYING GTA 6 EARLY ACCESS GAMEPLAY",
 "source_channel": "IShowSpeed",
 "source_url": "https://www.youtube.com/watch?v=...",
 "folder": "ishowspeed-gta-6-first-day",
 "cam": [0, 462, 388, 240],
 "shorts": [
  {
   "slug": "speed-needs-a-key-gta6",
   "title": "Speed found out you need|a KEY to steal cars in GTA 6",
   "topic": "Details and secrets",
   "format": "Single moment",
   "segments": [
    {"s": 18.0, "e": 22.2, "fix": {"corn": "car,", "tap": "chat"}},
    {"s": 26.0, "e": 33.2, "fix": {"beep": ""}},
    {"s": 44.5, "e": 52.0},
    {"s": 54.3, "e": 65.9, "label": "Then a plane flies over"}
   ],
   "post": {
    "youtube": {"title": "Speed found out you need a KEY to steal cars in GTA 6",
                "description": "Some cars in GTA 6 are keyless, and you can't just jump in and drive off.\n🎥 @IShowSpeed\n#GTA6 #IShowSpeed #GTA6Funny #Shorts"},
    "instagram": {"caption": "\"Since when in GTA you need a key to steal a car?\"\nDid you know about this one?\n🎥 @ishowspeed\n#gta6 #ishowspeed #gta6funny #gtavi #gta6details"},
    "tiktok": {"caption": "Speed tried to steal a truck in GTA 6 and the game said no 😭\n🎥 @ishowspeed\n#gta6 #ishowspeed #gta6funny"},
    "credit": "IShowSpeed"
   }
  }
 ]
}
```

## thumbs.json

A list at `jobs/<id>/thumbs.json`, one entry per short.

| Field | Meaning |
|---|---|
| `slug` | Which short. |
| `text` | The hook, readable on its own without the title: five to eight words over three lines (see `style.md`). `|` starts a new line; `*word*` is yellow. Keep each line to two to four words and about 17 characters: the text is sized to the longest line. A first line of `TOP 5` becomes the yellow badge. |
| `game` | `{"t": seconds in the source, "x": left edge of the 1080-wide crop in the frame scaled to 1920 high}`. Pick a bright frame with the subject large and in the lower two thirds. Optional `"zoom"` (default 1) enlarges the frame before the crop, and `"y"` (default 0) is the top edge of the crop in the enlarged frame: `"zoom": 1.2` pushes captions burned in along the bottom of a source out of the picture. With a zoom, `x` is measured in the enlarged frame (multiply by the zoom). |
| `face` | The inset box: `{"t": seconds, "crop": [x, y, w, h] in source pixels, "w": output width (about 640), "pos": [x, y], "rot": radians}`. With a facecam, the streamer's strongest expression from the clip, cropped tight. With no facecam, the on-screen detail that proves the hook (a number card, the wanted stars), or leave it out. |
| `badge` | Optional yellow badge text, for example `PART 4`. |
| `sub` | Optional small outlined line near the bottom. |
| `streaks` | `true` draws the orange and yellow diagonal lines under the text. Off by default; use them only as a divider between two pictures or two ideas. |
| `text_y`, `badge_y`, `badge_size` | Optional position and size overrides. |

For `game.x`: the frame is scaled to 1920 high, so a 16:9 source becomes 3413 wide and `x` runs from 0 to 2333. To put a source pixel column at the left edge, `x` = that column x 1920 / source height (x 1.778 for 1080p, x 2.667 for 720p). This is a different scale from a segment's zoom `x`. Render, look at the image, adjust.
