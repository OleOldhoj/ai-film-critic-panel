---
name: film-critic-panel
description: Puts a finished video in front of a panel of five independent AI film critics (hook, sound-off viewer, editor, picture, sound and truth), merges their scores into one verdict with timestamps, then checks the next cut against the same list. Use when asked to review, critique, rate, score or improve a video, film, Short, Reel, TikTok, ad, explainer or launch film, to get feedback before publishing, or to compare two cuts.
---

# Film critic panel

Five critics watch the film alone. None of them made it, none of them sees what the others wrote. A jury chair merges the verdicts into one short fix list. You fix, and a new panel checks the next cut.

Needs `ffmpeg`, `ffprobe` and Python 3.9 or newer. No API key and no upload: the film stays on this computer, apart from the still pictures, measurements and captions the critics get.

`S` below is the folder of this file.

## 1. Collect the evidence

```sh
python3 S/scripts/evidence.py film.mp4 review/v1 --words captions.srt
```

It writes `review/v1/`: `hook.jpg` (the first 3 seconds, 12 frames), `hook-words.txt` (what is said in the first 5 seconds), `sheet-1.jpg`, `sheet-2.jpg`... (the whole film, 2 frames a second, time on every frame), and `evidence.json` (length, still stretches, black frames, cuts, loudness, peak, silences, the words with times). `--words` takes an .srt, a .vtt or a .json with `words: [{text, start, end}]`. Leave it out when there are no captions; say so in the brief.

Also write `review/v1/brief.md`, five lines at most: who it is for, where it is shown, what the viewer should know or do at the end, claims with their sources, and rules the owner has set. Write facts only. Never write what you tried to do, what you like, or what you already know is wrong.

## 2. Seat the panel

Start five NEW agents at the same time, one per critic in `references/critics.md`. Give each one only: its own critic text, the shared rules from that file, the path of the evidence folder, and the exact files it may open. Each writes `review/v1/<critic>.json`.

- The one who made the film never judges it, and you do not tell a critic what another one said.
- No agent tool? Do the five roles one after another, finish and save each one before you read the next role, and tell the user that the critics were not independent.

## 3. The verdict

```sh
python3 S/scripts/verdict.py review/v1
```

It prints the scorecard and writes `verdict.md` and `verdict.json`: the panel score, where the critics disagree, and the fixes in order. A fix that several critics found comes first, then the most serious. The verdict is:

| Verdict | When |
|---|---|
| SHIP | score 8 or more, no critic under 6, no blocker |
| ONE MORE CUT | everything else |
| START OVER | score under 4, or the hook critic gives 3 or less and the muted viewer cannot say what the film is about |

A blocker is something wrong or broken: a false claim, unreadable text, a missing sound, a black frame. One blocker stops the release, whatever the score is.

## 4. Fix, then a new panel

Fix the top of the list first, at most eight things. Check every remark against the film before you act: critics can be wrong. If you do not follow one, write the reason in `review/v1/declined.md`.

Make the new cut, collect evidence in `review/v2`, and seat five NEW agents. This time they also get `review/v1/verdict.json` and must mark every fix FIXED, PARTLY or STILL THERE, and list new faults. Then:

```sh
python3 S/scripts/verdict.py review/v2 --before review/v1
```

Stop at SHIP, after three rounds, or when the score moves less than half a point. A panel cannot tell how many people will watch: it finds faults. Say that when you report.

## Report to the user

Score before and after per critic, what was fixed, what was not and why, and the verdict. Always say when a critic judged sound from measurements: agents see pictures and read numbers, they do not hear.
