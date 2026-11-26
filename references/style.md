# Look and legibility

If the project has its own style notes or a reference thumbnail, follow those first.

## Thumbnails

A thumbnail has one job: make someone scrolling a feed stop, read, and want the answer. It does that with two things, in this order: **a hook they can read**, and **a face or a picture that carries the feeling**. Bold thumbnails get more clicks than plain ones; this was measured on a real page, and it is the reason for the look.

If the project has a channel already, look at its existing thumbnails first (ask the owner for a screenshot of the channel page if there is none in the project) and match them. The defaults below are that house style.

### 1. The hook text

- **The text is the hook, and it must work on its own.** Someone who sees only the thumbnail, with no title under it, should know what happens and want to see it. It can be the title itself or a tighter version of it: "SPEED CAN'T STEAL A CAR IN GTA 6", "THEY JUMPED KAI CENAT IN GTA 6", "STOP DRIVING EVERYWHERE IN GTA 6". A bare label ("HIDDEN TREASURE", "NO MORE SLOW-MO") is not a hook: it names a thing without saying what happens to whom.
- **Five to eight words over three lines**, two to four words a line, nine words at most. `thumbs.py` sizes the text to the longest line, so keep the lines close to the same length and none longer than about 17 characters. It warns under three words, over nine, and over three lines.
- **Name people; never write he, she, they, him, her, his or their.** A thumbnail is seen alone, so a pronoun points at nobody: "HE PRESSED TAKE DEAL" says nothing, "LACY PRESSED TAKE DEAL" says who. Use the streamer's name, or the character's ("MANDY", "JASON"), or a group by name ("DYLAN'S CREW"). Rewrite the line rather than squeeze in a pronoun to save a word.
- **One part in yellow** (`*word*`): the creator's name when the clip is about what they did, otherwise the key phrase ("*STOP DRIVING*", "*AUTOSAVE* LOST"). Never the whole text.
- State what happens, with the concrete detail: a name, a number, an object. "ROBBERIES PAY UP TO $200,000" beats "BIG MONEY". It must be true of the clip.
- Very large condensed italic capitals, white with a thick black outline, tilted a few degrees upward, at the top of the frame. All of that is automatic.
- **No lines across the picture by default.** The orange and yellow diagonal streaks are a divider, not decoration: over a single frame they cut the picture in two for no reason and look cheap. Turn them on (`"streaks": true`) only when there is something to separate, such as a thumbnail that joins two different pictures or sets two things against each other ("GTA V vs GTA VI").
- A yellow badge for list and series tags ("TOP 5", "PART 4").

### 2. The face: the streamer's best expression

When the source has a facecam, the thumbnail shows the streamer's face in the inset box (`face` in `thumbs.json`: yellow border, slightly tilted, in the lower half). This is the second thing a viewer looks at, so choose it deliberately:

- **Hunt for the strongest expression in or right around the clip**: shouting, jaw dropped, hands on head, furious, laughing hard, about to cry. Run `sheet.py` over the clip's seconds at `--every 0.5` around the loud moments (the peak of a reaction lasts well under a second) and pick the single best frame. A neutral, talking or mid-blink face is a wasted inset; if the clip has no strong expression, take the best one from the same scene.
- The expression must match what the hook says. An angry face on a "can't steal a car" hook, a shocked face on a discovery.
- Crop tight: head and shoulders, the face filling most of the box. Read the facecam box off `sheet.py --grid` and crop inside it.
- Make it big: `w` about 640 of the 1080 width. Place it so it covers neither the subject of the background frame nor the text.

When the source has **no face** (narrated or gameplay-only video), use the inset for the one detail that proves the hook instead: the on-screen number, the wanted stars, the item, the map marker. Or pick a background frame where a game character's face fills the lower half.

### 3. The background frame

- A bright, clear frame from the clip with the subject large and in the lower two thirds, because the hook covers the top third. Look at a sheet of candidates before choosing `game.t`; never take the first frame of the clip by default.
- Avoid menus, maps, night scenes, motion blur, and frames where the source's own graphics or captions sit behind the hook text. If the source has captions burned in along the bottom, set `"zoom": 1.2` in `game` so they fall outside the picture.
- At most three things in the picture: the hook, the face (or detail inset), and the subject. A fourth competes with the rest.
- Strong contrast between text and picture. A dark or muddy frame loses to a bright one; change `game.t` before reaching for more text.
- Real frames only. Nothing in the picture that does not happen in the clip.

### 4. Check it at feed size

A thumbnail is shown about 120 pixels wide in a feed. Run `thumbs.py <job> --small` and read the strip: the hook must be readable and the face or subject clear at that size. Then look at each full image: no line clipped at the edges, the inset actually present, the badge and inset not covering a face or the subject.

### Scoring a thumbnail

Score each 0 to 3 and rework anything under 15 out of 21.

| Question | What 3 looks like |
|---|---|
| Hook | Reads as a whole thought without the title, and leaves one thing the viewer wants to see |
| Readable | Every word legible in the `--small` strip |
| Face or subject | A strong expression that fits the hook, or one clear subject, large |
| Contrast | Bright, saturated, text stands off the picture |
| Simplicity | Three elements or fewer, nothing behind the text |
| Specific | Names who and what, with a concrete detail |
| Honest | Shows and says something that is in the clip |

When a short matters, make two or three variants that differ in one thing (the words, the frame, or the face) and hand them all over, so the owner can test them.

## Safe zones on a 1080x1920 short

Platform buttons and text sit over parts of the frame. Keep words out of them.

| Zone | Pixels | What covers it |
|---|---|---|
| Top | 0 to 220 | Platform header, search |
| Bottom | 1500 to 1920 | Caption, account name, audio label |
| Right | x 940 to 1080, between y 900 and 1700 | Like, comment, share buttons |

The renderer's defaults respect these: title box near y 110 to 250, captions at y 1340 to 1560 depending on layout, progress bar on the bottom edge where nothing is read.

## Captions

- One to three words on screen at a time, the spoken word in yellow. This is the renderer's default and suits fast speech.
- Captions must match what is said. Read the caption text in the render log every time.
- Swears are masked on screen (`f***`) and left in the audio. Slurs are masked on screen and silenced in the audio. Both happen automatically.
- Where game dialogue and the streamer overlap, caption the streamer and drop the game's words with `fix`.
- No captions over a stretch with no speech: use `nocap`, or an empty word file, so a stale word is not left hanging on screen.

## Sound

- The renderer sets loudness to about -14 LUFS, which is what the platforms normalise to, and fades a few hundredths of a second at every join so cuts do not click.
- `check.py` measures the finished file. A true-peak warning means the loudest moment is close to clipping; it is usually fine for a scream, but listen to it.
- No music beds or sound effects are added. Stream audio already carries game sound and the streamer's own music, and adding more buries the voice and raises the odds of a copyright claim.
