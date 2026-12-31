# Film Critic Panel: AI video review by five critics

**Get honest feedback on your video before you publish it.** Film Critic Panel is a free, open source skill for Claude Code and other AI coding agents. Five independent AI film critics watch your film, give it a score, and hand you one fix list with timestamps. You fix it, and five new critics check the next cut.

Works on YouTube Shorts, Reels, TikToks, ads, explainers, launch films and trailers. No API key. Your film is not uploaded to a video service: it stays on your computer, and only still pictures, measurements and the captions go to the AI agent you already use.

[Website and before/after films](https://filmcritic.oldhoj.com) | [Real scorecards](docs/scorecards.md) | [Install](#install)

![Before and after: three films, first cut and the cut after the panel](docs/img/before-after.webp)

## Did the films get better?

We made three Shorts, showed them to the panel, fixed the list, and showed the new cuts to five **new** critics.

<!-- scores -->
| Film | First cut | Second cut | Third cut | What changed most |
|---|---|---|---|---|
| [Why Do Your Jeans Have That Tiny Pocket?](https://filmcritic.oldhoj.com/jeans-pocket/) | 7.3 | 8.0 | - | The watch was cut in half |
| [Your Phone Has More Switches Than Earth Has People](https://filmcritic.oldhoj.com/phone-switches/) | 6.6 | 7.8 | 7.6 | The busy phone was asleep |
| [What If Your Microwave Door Had No Dots?](https://filmcritic.oldhoj.com/microwave-dots/) | 7.0 | 7.7 | 7.5 | Nothing bounced back |
<!-- /scores -->

The scores come from AI critics. They count faults, they do not predict views. All verdicts, also the harsh ones, are in [docs/scorecards.md](docs/scorecards.md).

## Meet the panel

| Critic | Watches | Asks |
|---|---|---|
| **The stranger with a thumb** | the first 3 seconds | Would I stop scrolling? |
| **The viewer without sound** | the whole film, muted | What was it about? |
| **The editor** | pace and structure | Which 3 seconds would nobody miss? |
| **The picture critic** | design, text, camera | What is cut off, crowded or too small? |
| **Sound and truth** | loudness, words, facts | Is it true, and does the picture say the same? |

The critics never see each other's notes, and none of them made the film. That matters: an AI that reviews its own video is far too kind.

## Install

As a Claude Code plugin:

```
/plugin marketplace add OleOldhoj/ai-film-critic-panel
/plugin install film-critic-panel@film-critic-panel
```

Or as a plain skill, for any agent that reads `SKILL.md` files:

```sh
git clone https://github.com/OleOldhoj/ai-film-critic-panel
mkdir -p ~/.claude/skills
ln -s "$PWD/ai-film-critic-panel/skills/film-critic-panel" ~/.claude/skills/film-critic-panel
```

You need `ffmpeg` (with `ffprobe`) and Python 3.9 or newer. There are no Python packages to install.

## Use

Say it in plain words:

- "Review my video `launch.mp4` with the film critic panel."
- "Rate my Short before I publish it."
- "Compare `cut1.mp4` and `cut2.mp4`. Did it get better?"

What happens:

1. **Evidence.** A script makes contact sheets with the time on every frame, and measures length, cuts, still stretches, black frames, loudness and silences.
2. **Panel.** Five agents judge the film at the same time, each from its own seat.
3. **Verdict.** `SHIP`, `ONE MORE CUT` or `START OVER`, with the fixes in order. A fault that several critics found comes first.
4. **New cut, new panel.** Five fresh critics check whether each fault is really gone.

You can also run the two scripts yourself:

```sh
python3 skills/film-critic-panel/scripts/evidence.py film.mp4 review/v1 --words captions.srt
python3 skills/film-critic-panel/scripts/verdict.py review/v2 --before review/v1
```

## When is a film ready?

`SHIP` needs a panel score of 8 or more, no critic under 6, and no blocker. One blocker (a false claim, unreadable text, a black frame) stops the film, whatever the score is.

## Questions

**Can AI review my video?**
Yes, with limits. It is good at finding faults: a slow first second, text over text, a wrong number, a picture that says something other than the voice. It cannot tell you how many people will watch.

**Do the critics hear the film?**
No. They see pictures and read measurements and captions. Music taste and voice acting still need your ears.

**Is it free?**
Yes, MIT licence. You pay only for the AI agent you already use. One round starts five agents.

**Which videos does it take?**
Everything your ffmpeg can open: MP4, MOV, WebM, MKV. Vertical and horizontal. It was built for short films of up to a few minutes; long ones work, but with fewer frames per second.

**Do I need captions?**
No, but they help a lot. Give it an `.srt`, `.vtt` or `.json` file with word times.

**What about AI generated videos and films made in code?**
That is what we use it for. It is just as happy with a film from a camera.

## Good to know

- The critics can be wrong. The skill tells your agent to check every remark against the film, and to write down why when it does not follow one.
- Scores move by about half a point between panels. Smaller changes mean nothing. In our own test the second cut gained 0.7 to 1.2 points and the third cut gained nothing, so the skill stops after three rounds.
- The last panel is still worth it: it found a false sentence that two earlier panels had missed.

## Thanks

The idea that the builder never judges, and that every new cut gets fresh critics, comes from the Gauntlet loop in [motion-video-kit](https://github.com/echris6/motion-video-kit) by echris6 (MIT). The panel, the scripts and the scoring here are new.

Made by [oldhoj.com](https://oldhoj.com). Found a bug or want a sixth critic? [Open an issue](https://github.com/OleOldhoj/ai-film-critic-panel/issues).

MIT licence.
