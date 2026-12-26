# Originality check

Do this on the one-line idea, before writing the script. It is the cheapest moment to change it. Nothing here is legal advice, and a search can only find similar work, never prove there is none.

What matters: a general idea is usually free for anyone to use; the way someone told it is not (their lines, characters, sequence of scenes, twist, art, music). We hold ourselves to more than that: a viewer should not think "I have seen this one".

## 1. Search (about 2 minutes)
1. **YouTube first.** Ordinary web search barely sees Shorts. In the built-in browser open `https://www.youtube.com/results?search_query=...` and read the titles:
   - the rule in plain words + `roblox story`
   - `in this town` + the trigger, then `in this world` + the penalty
   - the twist in plain words
2. **Web, all in one message:** rule + "short story"; rule + "film OR book OR episode"; twist + "ending explained". Pages that summarise "In this town" compilations are useful: search the rule + `videohighlight`.
3. Read `library/stories.json`: do not repeat our own stories or the five studied ones.
Read titles and summaries only. Do not watch, download or transcribe other people's videos.

## 2. Judge
Compare five things with each close match: trigger, penalty, twist, hero's problem, key scenes.
| Finding | Verdict |
|---|---|
| Any video with the same trigger and penalty, or the same twist | `taken`: change the rule or the twist, then search again |
| One of the five matches, the rest differ | `clear`: write down what differs |
| Nothing close | `clear` |

Fast ways out of `taken`: swap the trigger for something nobody uses, make the penalty something oddly specific instead of "vanish", or keep the feeling and change the whole rule. Crowded in December 2026: bells and freezing, one lie a day, limited jumps or words, wrist counters, soulmate strings, choosing a parent, vanishing at a set time.
Also taken when checked on 2026-12-24, many of them nearly word for word: sorry makes you shrink, snow or a cloud on liars, no laughing, empty chair, rain that erases you, one shoe outside, scarecrows, returning borrowed things, one extra person in the photo, never wave back, falling into the sky, chalk line, holding a rope, exactly 100 people, banned mirrors, humming or music that must not stop, writing on windows, melting snowmen, endless hide and seek, the last bite, birthdays that add or remove floors, a key that opens nothing, echo in the well, blank postcard, no clapping at the parade, biggest fear as your power, arrows over heads, a personal monster (also under the bed), the sun rising on smiles, one wish, voting for a villain, someone else feeling your pain, the hat or crown that rules, parents' lies coming true, statues for heroes, owning only what you carry, finders keepers, a town on a train, the loudest person rules, lights that must stay on or off or get stolen, a town that sleepwalks, everyone is an alien.
Christmas, checked 2026-12-25: very crowded. Taken nearly word for word: "everyone / nobody believes in Santa except me", everybody is Santa, two Santas and one is fake, Santa takes instead of gives, awake on Christmas Eve, Santa stuck in a chimney or closet, a late answer to a letter, asking Santa to make a parent laugh again. A thief Santa is fine only with its own twist.
**Lesson:** nearly every rule shaped "never do X" or "X makes you Y" exists. What is still free is mostly the twist and an odd everyday chore or object as the rule. Draft 6-8 ideas, search 12-15 phrases for all of them in one go (fetch the result pages from the open YouTube tab and list only the titles), drop, redraft.

Then write every line yourself. Never paraphrase a found video scene by scene, and never reuse a found character, name, title or line.

## 3. Record
In `plan.json` (make.py will not finish a video without it):
```json
"originality": {
  "date": "2026-12-23", "for": "<the rule, word for word>", "verdict": "clear",
  "searches": ["at least 4, including 2 on YouTube"],
  "closest": [{"what": "title or link", "same": "...", "different": "..."}]
}
```
`closest` lists the 1-5 nearest finds, even when clear. If the rule changes, the check is void and must be done again. Tell the user the verdict and the closest match in one line when you pitch the idea.

Also ours or licensed: the voice, sounds, characters and skins are made here. Do not add other people's music, logos, brand names or images.
