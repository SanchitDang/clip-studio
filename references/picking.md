# Picking moments, and the words that go with them

## Kinds of moment

Tag each candidate in the inventory with one kind. A good batch has several kinds, not ten of the same.

| Kind | What it is | What makes it work |
|---|---|---|
| Reaction | The streamer shocked, scared, delighted or disgusted by something on screen | The thing is visible in frame, the reaction is loud or quotable |
| Fail | A crash, death, botched plan, or confident claim followed by the opposite | Setup and payoff within about 25 seconds |
| Discovery | Finds a game mechanic, detail, secret or location | The viewer learns something they can go and try |
| Rant | A sustained bit: complaint, speech, roast | Stands alone with no context, escalates, ends on a line |
| Opinion | A verdict on the game: graphics, driving, story, performance | Clear position, short |
| Interaction | With an NPC, with chat, with another streamer | Both sides are audible or readable |
| Running gag | The same joke recurring across the stream | Three or more instances, each short: a list in the making |

## The scoring rubric

Six questions, each 0, 1 or 2. Keep a candidate at 8 or more out of 12. Write the score next to each candidate so the choice can be explained later.

| Question | 2 | 1 | 0 |
|---|---|---|---|
| Opens cold | The first line makes sense to someone who saw nothing before | Needs the title box to make sense | Needs earlier context |
| One event | One thing happens, or one point is made | Two related things | Rambles |
| Payoff | Ends on a laugh, a line, or a visible result | Trails off slightly | No ending |
| On screen | What is being talked about is visible in the frame | Partly, or briefly | Menu, loading screen, black, unrelated footage |
| Clear voice | The voice that carries the clip is easy to hear: usually the streamer, sometimes the NPC or caller the clip is about | Audible but competing with other sound | Buried, or mostly unrelated cutscene audio |
| Length | 12 to 45 seconds after trimming | 45 to 60 | Cannot be cut under 60 |

Score "On screen" from frames, not from the transcript. It is the question most often answered wrong, because the transcript reads the same whether the screen shows the event or a pause menu.

## Formats

- **Single moment.** One event. Usually two to four segments from the same minute or two, cutting the dead air between setup and payoff. Label segments only when a label adds something ("10 seconds later", "It was his car").
- **Top 5 / list.** Five to seven beats of 5 to 12 seconds each, from different parts of the stream, sharing a theme the title states. When the user asks for a specific count ("top 3"), use their count; set `format` to match ("Top 3 / list"). Number them in the labels and order them weakest to strongest so the best comes last ("5. The excuse" ... "1. Not a single crash"). Review and opinion lists use the subject as the label instead of a number ("Graphics", "Driving").
- **Themed compilation.** Several beats on one theme with no ranking: a running gag, one scene across several streamers, a streamer in one location.
- **Across streamers.** The same scene or the same game moment from several creators. This needs each creator's stream processed first; credit all of them.

Themes must come from the material. Left to your own choice, if only three beats fit, make a single-moment short of the best one instead of a padded list.

## Cut points

- Start about 0.2 s before the first word and end about 0.3 s after the last, on a finished sentence. A cut mid-word or mid-laugh is audible.
- The first three seconds must work as a hook on their own. If the strongest line comes late, consider opening on it.
- Keep enough setup to understand the payoff, and no more. When in doubt, cut the setup shorter and let the title box carry the context.
- Game dialogue inside a segment is fine when it is the thing being reacted to. When the game's lines are the point of the clip (an NPC encounter), caption them: they are usually far quieter than the commentary and unreadable without captions. When they are only background, drop their words with `fix` (map the word to `""`) so captions for the streamer and the game do not run together.

## The title box (the hook)

The title box stays on screen for the whole short, so it does the job of a hook card.

- Name the creator first when the clip is about what they did: "Speed found his own name in GTA 6". For a list, or a creator with a long name, lead with the subject and let the credit line carry the name.
- Two lines, split with `|`, each 26 characters or fewer. The box does not wrap, so a longer line runs off the frame; the renderer warns when one will.
- State what happens, not how to feel about it. "Jynxzi landed on the wrong runway" beats "You won't BELIEVE this landing".
- It must be true of the clip. A title that promises more than the clip shows costs the viewer's trust and the watch time with it.

## Titles: write several, score them, keep the best

The title decides most of whether a short gets opened, so do not ship the first one that comes to mind. For each short, write at least eight candidate titles that make different promises, then score each one 0 to 3 on three questions and use only a title that scores 7 or more out of 9.

| Question | 3 | 0 |
|---|---|---|
| Curiosity | Leaves one clear thing the viewer wants to see resolved | Tells the whole story, or is a vague tease with nothing concrete |
| Specificity | Names who, what and a concrete detail (a number, an object, a place) | Could describe a hundred clips ("funny GTA 6 moment") |
| Emotion | The feeling is obvious from the words: disbelief, embarrassment, delight | Flat description |

Things that raise a score honestly:

- A specific number beats a round one, and a real detail beats an adjective. "Everybody Peanut robs has exactly six dollars" beats "Peanut's funny robbery".
- A negative or a reversal reads stronger than praise, when it is true of the clip: "can't", "wrong", "did not", "the owner was right there".
- Front-load the subject. The first three words should say who and what.
- **Name people; never write he, she, they, him, her, his or their** in the title box, the YouTube title or the thumbnail. Each is read on its own, so a pronoun points at nobody: "He beat GTA 6" says nothing, "Lacy beat GTA 6" says who. Use the streamer's name, the character's ("Mandy", "Jason"), or a group by name ("Dylan's crew", "chat"). When a sentence would need the same name twice, rewrite it ("Chat rated Lacy 2/10. Lacy's own rating: 9.5") rather than fall back on a pronoun. Post descriptions and captions, which sit under the title, may use pronouns once the name has been said.
- For YouTube, longer specific titles are reported to break out more often than very short ones, so do not trim a good 70-character title to 40 for the sake of it. The title box on screen has its own limit (26 characters a line); the YouTube title can be a longer version of it.

The same title must be true of the clip. Score honesty first: a title that wins on curiosity by promising something the clip does not show is a 0.

When you hand shorts over, give the chosen title and the one or two best alternatives for each, so the owner can test them. YouTube's own title tests pick the winner by watch time, not clicks, which is one more reason the promise has to be kept.

## Post text

Write all three; they are different audiences and different limits.

- **YouTube.** Title under 100 characters (under 60 reads best), topic in the first three words. Description of one or two sentences that add something the title does not, then the credit line, then three or four hashtags ending in `#Shorts`.
- **Emoji at the end of the YouTube title.** When the clip has one clear emotion, end the YouTube title with one emoji for it, after a space. Pick from this table, and leave the emoji off when the feeling is mixed or flat (a calm review or an explainer):

  | The clip feels like | Emoji | Example title |
  |---|---|---|
  | Rage, rage bait, something unfair | 😡 or 🤬 | Lacy beat GTA 6 after 90 hours and the game never autosaved 😡 |
  | Devastated, crying, a loss | 😭 | Lacy beat GTA 6 after 90 hours and the game never autosaved 😭 |
  | A brutal fail, "I'm dead" | 💀 | He parked his car right on top of the loot bags 💀 |
  | Shock or disbelief | 😱 | The game shot him even though he pressed TAKE DEAL 😱 |
  | Laughing hard | 😂 | |
  | Embarrassed or awkward | 😳 | |
  | Delusional or cocky | 🤡 | |

  Write the title so its words already carry the feeling ("never autosaved", "still broke"), so the emoji confirms the feeling and does not invent it. Use one emoji only, never one that changes the meaning, and none in the on-screen title box. Check that the title still fits in 100 characters with the emoji included.
- **Instagram.** The first line must stand alone, since it is all most people see. A quoted line from the clip works well. End with a question that invites a comment when there is a natural one. Credit line, then three to five lowercase hashtags.
- **TikTok.** One short line of 5 to 10 words in a casual voice, with the subject in the first three words (TikTok search reads them), then the credit line and three or four hashtags.

Write the Instagram line for someone sending it to a friend ("this is you driving"), since sends count for more there than likes.

One emoji at most per caption, not counting the `🎥` in the credit line; the YouTube title's emotion emoji is separate from this. No `#fyp` or `#viral`. Nothing the video does not show. Put `SPOILER` at the start for story footage, and keep the spoiler itself out of the title.

Credit line format: `🎥 @handle` (one per creator for multi-streamer shorts). If you have not confirmed a handle, say so at handover.

## Asking subagents to mine a long transcript

Give each one a slice of `transcript.txt` and ask for, per moment: start and end second (checked with `tx.py words`), the exact line the streamer says, what is probably on screen, the kind, and a 1 to 5 strength. Ask them to mark lines they suspect are game dialogue, to ignore repeated-phrase loops, and to list what they left out and why. Tell them what has already been used so they do not propose it again. Their times still need `peek` and their "on screen" guesses still need frames.
