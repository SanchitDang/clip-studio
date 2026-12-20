# Where this skill's ideas come from

Clip studio was assembled in November 2026 from five clipping approaches, keeping what each did best. This page records what was taken from where, and what was left out on purpose, so later changes can be weighed against the reasons.

## What was taken

| Idea | From | Why |
|---|---|---|
| Spec file per source, renderer builds every short from it; multi-segment shorts; split / full / zoom layouts; per-segment facecam box; dashboard with topics, formats and post text; sections-only download for long streams | The scripts this skill grew out of, made for running YouTube, Instagram and TikTok shorts channels | Re-rendering and review cost nothing; one transcript read yields many shorts |
| Caption masking lists, rule-check idea, playbook rules (credit, spoilers, no auto-upload) | GTA 6 Clip Desk plugin (`gtavi-claudecode`, MIT, Bodila51) | Sensible defaults for a clipping page |
| Loudness tags that are relative to the stream (97th percentile and 6 dB over the median, or 9 dB over the previous 20 seconds); YouTube most-replayed peaks; tags written inline on the transcript; a shortlist to read before the transcript; real quality checks (loudness, black frames, silence, first-second sound) | `gta6-clipper` (MIT, nocodehack) | Finds the loud, visual moments a transcript read misses, and cuts how much text must be read |
| The stand-alone scoring rubric (several 0-2 questions, keep above a threshold); inventory pass before picking; contact-sheet review before calling a short finished; safe-zone numbers; measure loudness on the finished file; first-line and hashtag rules for post text | melvynx `clips` and `short-editing` skills | Makes picking explainable and catches layout faults before a full watch |
| Capability check before work starts; video files named by id; captions-first read; duplicate-line removal for auto-captions | `Youtube-clipper-skill` (MIT, op7418) | Each one prevents a failure that otherwise shows up mid-run |
| Title scoring (curiosity, specificity, emotion; write several, keep 7 of 9 or better); thumbnail limits (three or four words, three elements, readable at 120 px, adds to the title); per-platform caption rules; make variants that differ in one thing | `create-viral-content` (MIT, ice-ninja / aaaronmiller) | Titles and thumbnails decide whether a finished short is opened at all |
| Bold thumbnail lettering, badge and streaks | The owner's comparison of click rates on uploaded shorts | Measured, not assumed |

The first two rows are code this skill carries; the rest are ideas re-implemented here. The melvynx pack ships no licence, so nothing was copied from it.

## What was left out, and why

- **Face detection and tracking, punch-in zooms, overlay dodging** (`gta6-clipper`). They need OpenCV and MediaPipe models. Reading the facecam box off a grid image takes a minute and is exact. Worth adding if facecam boxes start costing real time.
- **Automatic dead-air cutting inside a segment** (`gta6-clipper`, `short-editing`). It suits scripted talking heads. In stream clips a pause is often the joke. Segments do the same job by hand.
- **Sound effects, meme gags, music beds** (`gta6-clipper`, `short-editing`). Stream audio already has game sound and music; more layers bury the voice.
- **Chat spikes and viewer-clip signals** (`gta6-clipper`). They rely on unofficial Twitch and Kick endpoints that break without notice. Loudness and most-replayed data cover most of the same moments.
- **Live mode, auto-posting, schedulers, self-updating, running agents with permissions off** (`gta6-clipper`). Posting stays a human decision, and a tool that updates itself or bypasses permission prompts is not something to install lightly.
- **The Node and Chrome render engine and motion-design stage** (`short-editing`). It is built for explainer videos; in gaming clips the gameplay is the picture.
- **Bilingual subtitles and long landscape chapters** (`Youtube-clipper-skill`). A different product.

A caution on that source's numbers: it quotes click-rate statistics and 2026 platform policy changes, some of which contradict each other and none of which were checked here. The rules above are kept because they are sound on their own; the figures are not repeated. Its claim that platforms now cut reach for re-uploads with only minor edits is worth the owner checking directly.

## Known limits

- The moment finder hears and reads; it does not watch. Silent visual moments (a stunt with no reaction) only surface through most-replayed data.
- One facecam box per segment. A camera that moves mid-segment needs the segment split.
- Blur boxes are fixed rectangles. Anything that moves across the frame needs a generous box or several timed boxes.
- The limiter that protects peaks can pull a very spiky clip slightly under the loudness target; `check.py` reports the measured figure.
