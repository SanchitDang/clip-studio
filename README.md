# Clip studio

A Claude Code skill that turns long videos and streams into finished vertical shorts for YouTube Shorts, Instagram Reels and TikTok. Everything runs on your own computer with free tools. Nothing is uploaded for you.

It works with any long video where someone is talking: gaming and IRL streams, podcasts, interviews, webinars and talks. Facecam layouts are built in for streams that have one.

## What you get for each short

- A 1080x1920 video with a title box, the streamer's camera above the game, word-by-word captions and a progress bar.
- A thumbnail in a bold style, made from a real frame of the clip.
- Post text for YouTube, Instagram and TikTok, with the creator credited.
- A quality check: size, length, loudness, black frames, silence, title length, hashtags, credit.
- A place in a review dashboard, where you approve or reject each short, copy its post text, and later track its views.

## What you need

| Tool | For | Install on macOS | Install on Windows |
|---|---|---|---|
| ffmpeg with text support | Cutting, captions, thumbnails | `brew install ffmpeg-full` | `winget install Gyan.FFmpeg` (or Chocolatey / Scoop `ffmpeg`): a full build with the `subtitles` and `drawtext` filters |
| yt-dlp | Downloading video and audio | `brew install yt-dlp` | `winget install yt-dlp.yt-dlp`, or `yt-dlp.exe` from its GitHub releases in a folder on PATH. It also needs `deno` on PATH for YouTube (`winget install DenoLand.Deno`, or `deno.exe` beside `yt-dlp.exe`) |
| whisper.cpp and a model | Turning speech into text | `brew install whisper-cpp`, then put `ggml-large-v3-turbo-q5_0.bin` in `~/.cache/whisper-cpp/` | Unzip `whisper-bin-win-cuda-12.4.0-x64.zip` (NVIDIA cards) or `whisper-bin-x64.zip` (no GPU) from the whisper.cpp GitHub releases and add the folder to PATH; put the same model in `%USERPROFILE%\.cache\whisper-cpp\` |
| Python 3 with numpy | Running the scripts | `python3 -m pip install numpy` | `python -m pip install numpy` |

Check everything at once:

```
python3 ~/.claude/skills/clip-studio/scripts/env.py                        # macOS
python "$env:USERPROFILE\.claude\skills\clip-studio\scripts\env.py"         # Windows (PowerShell)
```

It prints `READY`, or names what is missing and how to get it. No API keys or paid services are used.

On Windows with an NVIDIA card the CUDA build of whisper.cpp transcribes on the GPU by itself; it carries its own CUDA libraries, so only a current NVIDIA driver is needed. Video is encoded on the CPU (libx264) on both systems.

## Setting up on Windows with an NVIDIA GPU

The skill was written on a Mac and runs the same on Windows 10 and 11. Transcription uses the graphics card; everything else, including video encoding, uses the CPU. No CUDA toolkit has to be installed: the whisper.cpp download carries its own CUDA libraries, so a current NVIDIA driver is enough. Run `nvidia-smi` to see the driver and the highest CUDA version it supports; any driver that reports CUDA 12.4 or later runs the build named below.

1. **Put the skill in place.** Clone or unzip it to `%USERPROFILE%\.claude\skills\clip-studio`, so that `SKILL.md` is at `...\skills\clip-studio\SKILL.md`.
2. **Python and numpy.** Install Python 3 from python.org or `winget install Python.Python.3.12`, then `python -m pip install numpy`.
3. **ffmpeg.** `winget install Gyan.FFmpeg` (or `choco install ffmpeg`, or `scoop install ffmpeg`). Check that it can burn text: `ffmpeg -filters` must list `subtitles` and `drawtext`.
4. **yt-dlp and deno.** Download `yt-dlp.exe` from the yt-dlp releases page on GitHub and `deno-x86_64-pc-windows-msvc.zip` from the deno releases page, and put `yt-dlp.exe` and `deno.exe` in one folder, for example `%USERPROFILE%\tools\yt-dlp`. yt-dlp needs deno to read YouTube; without it some video formats are missing.
5. **whisper.cpp for NVIDIA.** From the whisper.cpp releases page on GitHub (`ggml-org/whisper.cpp`) download `whisper-bin-win-cuda-12.4.0-x64.zip` and unzip its `Release` folder to, for example, `%USERPROFILE%\tools\whisper-cpp`. On a PC with no NVIDIA card use `whisper-bin-x64.zip` instead; it works the same, on the CPU and more slowly.
6. **Add both folders to your PATH** (Start, "Edit environment variables for your account", Path, New), then open a new terminal.
7. **The model.** Download `ggml-large-v3-turbo-q5_0.bin` from `huggingface.co/ggerganov/whisper.cpp` into `%USERPROFILE%\.cache\whisper-cpp\`.
8. **Check.** In PowerShell:

```powershell
$S = "$env:USERPROFILE\.claude\skills\clip-studio\scripts"
python "$S\env.py"
```

It must print `READY`. The fonts it looks for, Impact and Arial Black, ship with Windows.

To confirm the graphics card is being used, run `whisper-cli` once on any audio file without `-np` and look for these lines in what it prints at the start:

```
ggml_cuda_init: found 1 CUDA devices
whisper_init_with_params_no_state: use gpu    = 1
whisper_backend_init_gpu: using CUDA0 backend
```

On an RTX 3070 Ti (8 GB) five minutes of speech took under seven seconds, about 45 times real speed.

What is different on Windows, all handled by the scripts:

- Use `python` where this page says `python3`.
- Files are read and written as UTF-8, so emoji in titles and post text survive.
- "Show in Finder" on the dashboard becomes "Show in Explorer".
- In `shorts.json`, write the `source` path with forward slashes (`"C:/clips/media/raw/x.mp4"`) or doubled backslashes.
- `nohup ... &` becomes `Start-Process`; the exact line is under "Commands you can run yourself".

## How to use it

Open Claude Code in the folder where you keep your clips and ask in plain words. For example:

- "Make shorts from this stream: <link>. The creator is IShowSpeed."
- "Find the 10 best moments in this video and cut a mix of single clips and top 5 lists."
- "Clip the part where he crashes the plane, around 4 hours 30 in."
- "Make more clips from the Jynxzi stream we already did."
- "Redo the thumbnails for the Speed shorts with shorter text."
- "Rebuild the dashboard."

You can also type `/clip-studio`.

Tell Claude who made the video and that you are allowed to clip it. If the folder has its own rules file (`CLAUDE.md` or `playbook.md`), Claude follows it over the skill's defaults.

## What happens, step by step

1. **Get the audio and transcribe it.** Only the audio is downloaded at first, so a 24-hour stream is fine. Transcription runs at about 20 times real speed on an Apple Silicon Mac (about 45 times on an RTX 3070 Ti) and can be resumed.
2. **Find the moments.** A script lists the loudest, most-replayed seconds with the words around them. Claude reads that list and the transcript, scores each candidate, and chooses single moments and lists.
3. **Download only those moments.** A few minutes of video, not the whole stream.
4. **Check the picture and exact timing.** Claude looks at frames to find the facecam, spot menus or dark scenes, and see what needs blurring.
5. **Write the plan and render.** Each short is described in a file called `shorts.json`. A script builds the videos from it.
6. **Check, thumbnail, dashboard.** Each short is checked, given a thumbnail, and added to `dashboard.html`.
7. **You review and post.** Claude tells you what it could not verify. Uploading is always done by you.

Because each short is built from its line in `shorts.json`, a fix is a small edit and one command, not a redo.

## Where things go

```
jobs/<id>/           one folder per source: transcript, shortlist, shorts.json, thumbs.json
jobs/_sheets/        frame sheets Claude makes to look at the picture
media/raw/           downloaded video
media/<folder>/      finished shorts: <n>-<slug>.mp4, .jpg, .json
dashboard/           the review app (see below)
topics.txt           optional: the order of the dashboard sections, one topic per line
```

## Commands you can run yourself

These cost nothing and need no Claude usage. Run them from your clips folder. `S` stands for `~/.claude/skills/clip-studio/scripts`.

On Windows use `python` in place of `python3`, and set `S` once per PowerShell window with `$S = "$env:USERPROFILE\.claude\skills\clip-studio\scripts"`; the first command is then `python "$S\env.py"`. To run a long transcription in the background so that it survives closing the terminal, macOS uses `nohup python3 S/transcribe.py jobs/<id> > jobs/<id>/transcribe.log 2>&1 &` and Windows uses ``Start-Process -WindowStyle Hidden cmd -ArgumentList "/c python `"$S\transcribe.py`" jobs\<id> > jobs\<id>\transcribe.log 2>&1"``. Either way it is finished when `jobs/<id>/chunks/DONE` appears.

| Command | What it does |
|---|---|
| `python3 S/env.py` | Checks the tools are installed |
| `python3 S/render.py jobs/<id>/shorts.json [slug]` | Renders every short in that file, or just the named one |
| `python3 S/voice.py "text" [--voice am_michael]` | Speaks a voiceover line with the local Kokoro model so you can hear it before rendering; segments with a `vo` line get narration, captions and ducked game audio |
| `python3 S/thumbs.py jobs/<id> [slug]` | Makes thumbnails: the hook in three lines, with the streamer's face or a key detail in the inset |
| `python3 S/thumbs.py jobs/<id> --small` | Shows all thumbnails at phone size |
| `python3 S/check.py media/<folder>/<file>.mp4` | Runs the quality check on one short |
| `python3 S/dashboard.py` | Rebuilds the dashboard after shorts change |
| `python3 S/serve.py` | Opens the dashboard so you can review, save links and fetch view counts |

The other scripts (`fetch.py`, `transcribe.py`, `tx.py`, `sheet.py`) download, transcribe, look things up and make frame sheets. Each prints its own usage when run with no arguments.

## The dashboard

Start it with `python3 S/serve.py` (Windows: `python "$S\serve.py"`) from your clips folder. It opens `http://127.0.0.1:8765/dashboard/`.

| Screen | What it is for |
|---|---|
| Overview | How many shorts need review, are approved, posted or rejected; what to review next; which ones need a second look |
| Review | One short at a time. `A` approves, `X` rejects, arrow keys move, space plays. Add a note to say why |
| Library | Every short as a card, grouped by topic. Filter by status, creator and format, or search |
| Posted and stats | Paste a short's link after posting. The page reads its public view, like and comment counts and compares each short with your own median, by topic, format and creator |

Everything you decide is saved in the `dashboard/` folder of your clips project:

| File | What it holds |
|---|---|
| `state.json` | Your approvals, rejections, notes, post links and view counts. This is the one to back up. Rebuilding the dashboard never changes it |
| `data.js` | The list of shorts, rebuilt each time |
| `index.html` | The page itself |
| `checks-cache.json` | Saved quality-check results, so rebuilding is fast |

View counts are read from the public post page, with no account or API key. If a platform blocks that, type the number in next to the link. Opening `dashboard/index.html` directly as a file also works, but it is read-only. The "Show in Finder" button reads "Show in Explorer" on Windows and selects the file there.

The server only listens on your own computer, only writes to `dashboard/`, and never posts anything.

## What is in this folder

| File | What it is |
|---|---|
| `SKILL.md` | The instructions Claude follows |
| `references/picking.md` | How moments and titles are scored, list formats, post text |
| `references/spec.md` | Every field of `shorts.json` and `thumbs.json` |
| `references/style.md` | Thumbnail rules, safe zones on screen, captions, sound |
| `references/sources.md` | Which ideas came from which other tool, and what was left out |
| `scripts/` | The scripts described above, plus `common.py`, which they share |
| `assets/dashboard.html` | The dashboard page, copied into each project |
| `LICENSE` | MIT License |
| `NOTICE.md` | Credits and licence notes |

## Rules it follows by default

- The creator is credited in every post.
- Bare nudity is blurred and slurs are silenced, because platforms remove or strike for both.
- Story spoilers are labelled and kept out of titles and thumbnails.
- Titles and thumbnails only promise what the clip shows.
- Nothing is posted automatically.

Your own rules file can change any of these.

## What it does not do

- **Watch the video for you.** It listens and reads. A silent stunt with no reaction is only found if YouTube marks it as most replayed.
- **Find the facecam automatically.** Claude reads its position off a grid image.
- **Follow a moving object with blur.** Blur boxes are fixed rectangles.
- **Add music, sound effects or zooms.** Stream audio already has game sound and music.
- **Generate pictures.** Thumbnails are real frames, so a dark clip gives a dark thumbnail.
- **Post or schedule.** It tracks views only for links you paste in.

## Where it came from

Clip studio combines the pipeline built for running YouTube Shorts, Instagram Reels and TikTok channels with the best ideas from four other clipping and writing tools: `gta6-clipper`, the `clips` and `short-editing` skills, `Youtube-clipper-skill` and `create-viral-content`. Only ideas were taken from those; the scripts are our own, apart from two small word lists from the GTA 6 Clip Desk plugin. `references/sources.md` has the full list and `NOTICE.md` the credits.

It has been tested on one short video so far, by a fresh Claude session using only these instructions. It has not yet been run start to finish on a new long stream. The Windows port was tested the same way, on one short video, on Windows 11 with an RTX 3070 Ti.
