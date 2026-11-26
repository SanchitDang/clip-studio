---
name: clip-studio
description: Turn long videos and streams into finished vertical shorts (1080x1920 for YouTube Shorts, Instagram Reels, TikTok) with thumbnails, per-platform post text, a quality check and a review dashboard, using only free local tools (yt-dlp, whisper.cpp, ffmpeg). Use this whenever the user gives a video or stream link or file and wants clips, shorts, highlights, "top 5" compilations, funny moments, a clip of a specific moment, more clips from a source already processed, thumbnails for shorts, or the clip dashboard rebuilt, even if they only say "clip this", "find the best moments", or "make shorts from this". Prefer it over other clipping skills for gaming streams, reaction content and any source with a facecam.
---

# Clip studio

Long video in, finished shorts out. You do the judgement (which moments, where to cut, what to write); the scripts in `scripts/` do everything mechanical, for free, and can be re-run without you.

The design rests on one idea: **each short is described in a spec file, and the renderer builds the video from the spec.** Fixing a caption, a cut point or a title means editing a line of JSON and re-running one command. Never hand-build a short with one-off ffmpeg commands, because then nothing can be re-rendered, checked or listed on the dashboard.

Run every script from the project root (the folder that holds `jobs/` and `media/`). `S` below means this skill's `scripts/` folder.

## macOS and Windows

The scripts are the same on both. The commands below are written the macOS way; on Windows change three things:

| | macOS | Windows (PowerShell) |
|---|---|---|
| Python | `python3` | `python` |
| `S` | `~/.claude/skills/clip-studio/scripts` | `$S = "$env:USERPROFILE\.claude\skills\clip-studio\scripts"`, then `python "$S\env.py"` |
| Long job in the background | `nohup python3 S/transcribe.py jobs/<id> > jobs/<id>/transcribe.log 2>&1 &` | ``Start-Process -WindowStyle Hidden cmd -ArgumentList "/c python `"$S\transcribe.py`" jobs\<id> > jobs\<id>\transcribe.log 2>&1"`` |

Both background forms keep running after the terminal is closed, and either way you wait for `jobs/<id>/chunks/DONE`. Paths can be written with `/` or `\` on Windows. Inside `shorts.json` write a Windows path with forward slashes (`"C:/clips/media/raw/x.mp4"`) or doubled backslashes, because a single backslash is an escape in JSON. Read and write every project file as UTF-8: titles and post text contain emoji. On Windows with an NVIDIA card, a CUDA build of whisper.cpp transcribes on the GPU with no extra flags; video encoding stays on the CPU (libx264) on both systems.

## Layout of a project

```
jobs/<id>/            one folder per source video: info.json, audio.wav, transcript.*, candidates.txt, shorts.json, thumbs.json
media/raw/            downloaded source video (whole, or only the needed sections joined)
media/<folder>/       finished shorts: <n>-<slug>.mp4, .jpg (thumbnail), .json (details and post text)
dashboard/            the review app: index.html, data.js (rebuilt), state.json (decisions, post links, view counts)
```

If the project has a `CLAUDE.md`, `playbook.md` or similar, read it first. The owner's rules there (what to blur, what counts as a spoiler, thumbnail style, credit format, what needs approval) override the defaults in this skill.

## The workflow

### 0. Check the machine (first run only)

`python3 S/env.py` (Windows: `python "$S\env.py"`) — it must print `READY`. It names the fix for anything missing. The usual trap on macOS is that the default ffmpeg cannot burn in text; the scripts find `ffmpeg-full` on their own when it is installed. On Windows any full build works (the gyan.dev builds that winget, Chocolatey and Scoop install all include libass and freetype), and yt-dlp also needs `deno` on PATH to read YouTube properly.

### 1. Get the source ready

```
python3 S/fetch.py info <url> jobs/<id>        # title, channel, length, chapters, most-replayed data
python3 S/fetch.py audio <url|file> jobs/<id>  # audio only: enough to find moments, even for a 24-hour stream
nohup python3 S/transcribe.py jobs/<id> > jobs/<id>/transcribe.log 2>&1 &   # long: wait for jobs/<id>/chunks/DONE
```

On Windows the last line is (PowerShell, from the project root; it survives closing the terminal):

```
Start-Process -WindowStyle Hidden cmd -ArgumentList "/c python `"$S\transcribe.py`" jobs\<id> > jobs\<id>\transcribe.log 2>&1"
```

Transcription runs at roughly 20x real time on an Apple Silicon Mac and about 45x on an RTX 3070 Ti with the CUDA build, and resumes if interrupted. For anything over about half an hour start it in the background and wait for it; a short video takes seconds, so just run it directly.

**A local file** works the same way: `fetch.py info <file> jobs/<id>` and `fetch.py audio <file> jobs/<id>`, no download step, and its absolute path goes in the spec as `source`. Ask the user who made it and for the original link, since the file cannot tell you and the credit line needs both. `fetch.py captions` gets the platform's own captions in seconds when they exist; use them to start reading early, not for cut times.

Do not download a long stream's video yet. You only need the pictures for the moments you pick.

### 2. Find the moments

Read `jobs/<id>/candidates.txt` first. It lists the hottest seconds of the stream (sudden loudness, plus YouTube's most-replayed peaks) with the words around each, so the obvious reactions surface without reading hours of text.

Then read `transcript.txt` for what loudness cannot see: dry jokes, running gags, opinions, things said calmly. For a source over about two hours, hand the transcript to subagents in slices and ask each for candidates in the format below; reading it all yourself fills your context for no gain.

Work in two passes, because grabbing the first decent moment is how good ones get missed:

1. **Inventory.** List every usable moment with its time and a kind: reaction, fail, discovery (finds a game feature or detail), rant, opinion, NPC or chat interaction, running gag. Note which lines are game dialogue or cutscene and which are the streamer; transcripts do not mark speakers.
2. **Pick and score.** Score each candidate with the rubric in `references/picking.md` and keep the ones that score 8 or more out of 12. Then decide formats: a **single moment** (one event, with enough setup to understand the payoff) or a **list** ("Top 5 times...", five to seven short beats from different parts of the stream sharing a theme). Aim for a mix; lists need a theme the transcript really supports, not five unrelated clips.

`python3 S/tx.py find jobs/<id> '<regex>'` and `tx.py words jobs/<id> <start> <end>` look things up without re-reading.

### 3. Get the pictures and exact times

```
python3 S/fetch.py sections <url> jobs/<id> 5150-5265 58185-58530 ...   # each moment padded by 5-10 s
python3 S/tx.py at jobs/<id> 5180                                       # stream second -> second in the joined file
python3 S/tx.py peek jobs/<id> <start> <end> [...]                      # word times for a window, in joined-file seconds
python3 S/tx.py bounds jobs/<id> <start> <end>                          # where sound really starts and stops, from the audio itself
python3 S/sheet.py media/raw/<id>-sections.mp4 <start> <end>            # timestamped frames; read the image
python3 S/sheet.py media/raw/<id>-sections.mp4 <t> --grid               # 100 px grid: read off the facecam box
```

For a short source (under about 30 minutes) use `fetch.py video` and work in the video's own seconds instead.

Two things here decide whether a short works, and both are cheap to check and expensive to get wrong:

- **Peek every window before cutting it.** Times in the full transcript drift, and whisper invents repeated phrases over quiet stretches. `peek` re-transcribes just that window; keep windows under about 25 seconds. Start each segment about 0.2 s before its first word and end it about 0.3 s after its last, on a finished sentence.
- **Do not trust one peek on quiet speech.** Whisper is good on a loud voice and unreliable on quiet game dialogue under it: the same words can come back a second or two apart in two peeks, stamped all on one instant, or missing. When peeks disagree, or a line you can hear is absent, run `tx.py bounds` on the window. It reads the audio directly and prints where each run of sound starts and stops, marking the quiet ones. Set cut points and hand-written caption times from that.
- **Look at the frames.** Sheets land in `jobs/_sheets/`. A transcript cannot tell you the screen is a pause menu, a loading screen, nearly black, or showing something that must be blurred. It also cannot tell you where the facecam is, and streamers move it. Read the box off the grid as `[x, y, w, h]` in source pixels, and check it again for segments from a different part of the stream.

### 4. Write the spec, then render

Write `jobs/<id>/shorts.json`. `references/spec.md` has every field and a full example; the shape is:

```json
{"source": "/abs/path/media/raw/<id>-sections.mp4", "source_channel": "Streamer", "source_url": "...",
 "folder": "streamer-video-name", "cam": [0, 462, 388, 240],
 "shorts": [{"slug": "streamer-thing-game", "title": "Hook line one|hook line two",
             "topic": "Funny reactions", "format": "Single moment",
             "segments": [{"s": 18.0, "e": 22.2, "label": "optional", "fix": {"misheard": "said"}}],
             "post": {"youtube": {"title": "...", "description": "..."}, "instagram": {"caption": "..."}, "tiktok": {"caption": "..."}, "credit": "Streamer"}}]}
```

```
python3 S/render.py jobs/<id>/shorts.json [slug ...]
```

The render log prints the full caption text of every segment. Read it against what you expect to be said. One or two wrong words: `fix`. A missing, garbled or badly timed line: rewrite that segment's cached word file by hand (see `references/spec.md`), timing the words from `tx.py bounds`. Then re-render that slug. Wrong captions are the most common defect in finished shorts, and quiet game dialogue is where they cluster.

**Voiceover.** For a source where the explanation is on-screen text, or where the clip needs context the footage cannot give (a game secret, a breakdown, a how-to), add our own narration with a segment's `vo` line. `voice.py` speaks it with Kokoro, a free local text-to-speech model, and the renderer captions it and ducks the game under it. Write the lines yourself, in plain words, describing only what the footage shows; never read out another creator's script. Keep each line short enough to finish before the next line of dialogue you want heard (the log prints each voiceover's length), and use `vo_at` to land it on its moment. Preview a line with `python3 S/voice.py "text"`. One-time setup: `pip install kokoro-onnx soundfile` and put `kokoro-v1.0.onnx` and `voices-v1.0.bin` (https://github.com/thewh1teagle/kokoro-onnx/releases, model-files-v1.0) in `~/.cache/kokoro`.

A source with no facecam needs `"layout": "zoom"`; the default `split` layout stops with an error when there is no `cam` box, because guessing one gives a garbage crop.

Writing the words on screen and in the post: `references/picking.md` covers hooks, titles and post text. The short version: the title box is the hook and must make sense to someone who has never seen the stream; 26 characters a line at most; promise only what the clip shows. Name people in the title box and the YouTube title, never he, she or they; `render.py` warns when it finds one. Write at least eight candidate titles per short, score them (curiosity, specificity, emotion, each 0 to 3), and use one that scores 7 or more. When the clip has one clear emotion (rage, crying, shock, a brutal fail), end the YouTube title with one matching emoji (😡 😭 😱 💀); the table in `picking.md` has the list.

### 5. Check, look, thumbnail

```
python3 S/check.py media/<folder>/<n>-<slug>.mp4      # FAIL = fix and re-render; WARN = look and decide
python3 S/sheet.py media/<folder>/<n>-<slug>.mp4      # review sheet of the finished short; read the image
python3 S/thumbs.py jobs/<id> [slug ...]              # needs jobs/<id>/thumbs.json, see references/style.md
python3 S/thumbs.py jobs/<id> --small                 # all thumbnails at phone size (120 px wide); read the strip
```

The thumbnail carries the hook: five to eight words over three lines that make sense with no title under them (the title itself, or a tighter version), with the creator's name or the key phrase in yellow. Name people in it (LACY, MANDY, DYLAN'S CREW), never he, she or they: the thumbnail is seen without the title, so a pronoun points at nobody. When the source has a facecam, the inset shows the streamer's strongest expression from the clip (shouting, shocked, furious, laughing), found by sheeting the reaction at `--every 0.5`, not a neutral frame. With no face, the inset shows the on-screen detail that proves the hook. Choose the background frame from a sheet of candidates, never by default. Read `references/style.md` before writing `thumbs.json`; the `--small` strip shows whether it still reads at the size people actually see it.

On the review sheet confirm: the hook is readable on the first frame and not running off the sides, the facecam box shows a face in every segment (for `zoom`: the subject stays inside the crop in every segment), captions are not over anything important, any blur covers what it should for the whole segment, and no frame is a menu or loading screen.

### 6. Dashboard and handover

```
python3 S/dashboard.py            # rebuilds dashboard/ from every jobs/*/shorts.json (quality checks are cached per file)
python3 S/serve.py                # serves it at http://127.0.0.1:8765/dashboard/ so the owner can review and save
```

The dashboard has four screens: Overview, Review (one short at a time; A approves, X rejects), Library (filter by status, creator, format, topic) and Posted and stats (the owner pastes each post's link and the page fetches public view counts and compares them with their median). The owner's decisions, notes, links and counts live in `dashboard/state.json`. A rebuild never touches that file, and neither should you, except to read it: rejected shorts and their notes tell you what to fix or avoid next time, and the stats show which topics and formats are earning views.

Hand over with the list of shorts and, plainly, what you did not verify. You checked frames and captions, not the whole video with sound, so say that; name any short that is dark, plays over a menu, uses story footage, or has a WARN from the check. Nothing is uploaded by this skill. Posting is the owner's decision and action.

## Rules that hold unless the project's own files say otherwise

- **Credit the creator** in every platform's post text (`🎥 @handle`), and say when a handle is a guess.
- **Only clip sources the owner has the right to clip.** If permission is unknown, ask once before producing a batch. If you cannot ask, record it in each short's `post.note` so it shows as a warning on the dashboard.
- **Blur bare nudity and silence slurs.** Platforms remove or strike for both, which costs more views than the clip earns. The renderer masks and silences slurs on its own; nudity needs a `blur` box from you. Mark such shorts so they get an explicit yes.
- **Label story spoilers** in the post text, and keep them out of titles and thumbnails.
- **No fabricated content.** Titles, thumbnails and post text describe what is in the clip.

## Reference pages

- `references/spec.md` — every field of `shorts.json` and `thumbs.json`, layouts, blur, caption fixes. Read before writing a spec.
- `references/picking.md` — the scoring rubric, moment kinds, list formats, hooks, title scoring and post text. Read before picking and before writing titles.
- `references/style.md` — thumbnail rules and scoring, safe zones, caption rules. Read before making thumbnails.
- `references/sources.md` — what this skill took from which other clipping tool and why, and what it deliberately left out.
