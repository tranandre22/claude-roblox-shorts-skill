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
