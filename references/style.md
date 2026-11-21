# Look and legibility

If the project has its own style notes or a reference thumbnail, follow those first.

## Thumbnails

Bold thumbnails get more clicks than plain ones; this was measured on a real page, and it is the reason for the look.

- Very large condensed italic capitals, white with a thick black outline, tilted a few degrees upward.
- Three or four words in total is the target, six the limit. `thumbs.py` sizes the text to fill the width, so every extra word makes all of it smaller, and it warns past six. "SPEED LANDS A BACKFLIP" is strong; "PEANUT ROBS A STORE TO BUY A NECKLACE" is not.
- The thumbnail text adds to the title; it does not repeat it. Title and thumbnail are read together, so use the thumbnail for the feeling or the punchline and let the title carry the who and what. Title "Jynxzi landed on the wrong runway in GTA 6", thumbnail "SORRY, PETE". `thumbs.py` warns when the two are the same words.
- At most three things in the picture: the subject, the text, and one more (the face inset or the badge). A fourth competes with the rest.
- It must read at phone size. A thumbnail is shown about 120 pixels wide in a feed. Run `thumbs.py <job> --small` and read the strip: if the words or the subject are not clear there, simplify.
- The creator's name or the key phrase in yellow (`*word*`).
- Orange and yellow diagonal streaks under the title, added automatically.
- A yellow badge for list and series tags ("TOP 5", "PART 4").
- A bright, clear frame with the subject large. Avoid menus, maps, night scenes and frames with the game's own subtitles in them. Look at a few candidates with `sheet.py` before choosing `game.t`.
- A reaction face inset when there is a facecam; pick a frame where the expression is readable and matches the clip, not mid-blink. It does not have to be a shocked face: calm and amused expressions do as well or better.
- Neither the text nor the inset covers the subject or a face.
- Strong contrast between text and picture, and between subject and background. A dark or muddy frame loses to a bright one; change `game.t` before reaching for more text.
- Real frames only. Nothing in the picture that does not happen in the clip.

The lettering is the fixed part. Decoration is optional, and the picture and layout can vary from one thumbnail to the next.

After rendering, look at the result. Check that no line is clipped at the edges, the badge does not cover the face inset, and the face inset does not cover the subject.

### Scoring a thumbnail

Score each 0 to 3 and rework anything under 15 out of 21.

| Question | What 3 looks like |
|---|---|
| Subject | One clear subject, large, recognisable in a glance |
| Contrast | Bright, saturated, text stands off the picture |
| Simplicity | Three elements or fewer |
| Text | Four words or fewer, readable in the `--small` strip |
| Curiosity | Makes the viewer want the answer the clip gives |
| Fits the title | Adds to the title; together they tell one story |
| Honest | Shows something that is in the clip |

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
