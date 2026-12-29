# Read-along page (karaoke style, no audio)

A page where the words fill in time, ♪ marks the music, and the meaning sits beside each verse. It carries no sound: the user plays the song on their own player, or reads at the song's pace. The timing comes from the analysis, so finish that first.

## 1. Write the song file

List everything in the order it is sung, repeats included. Give music stretches in line-lengths.

```
[Refrain]
sung line
~ the same line in another script
= meaning of this line
> meaning of the whole section
[Music: Interlude 3]
[Verse 1]
...
```

`~`, `=` and `>` are optional. Use `>` for verse-by-verse meaning, which is the default, and `=` for line by line. The verse-and-meaning skill's converter can write the `~` lines.

## 2. Time it

Pick by what exists:

| Situation | Command |
|---|---|
| A recording and its known lyrics | `make_timeline.py song.txt --audio song.mp3 --lang te [--voice song-vocals.mp3] -o t.json` |
| New words for a song already timed | `make_timeline.py new.txt --like t.json -o new.json` |
| A new song, nothing recorded | `make_timeline.py song.txt --pulse 286 --group 5 -o t.json`, with the numbers from `pulse_grouping` or the chosen tempo (4/4: pulse is 4 times the BPM, group 4) |
| No model, or poor matches | Use the beat version, then the page's **Set timing** button |

With a recording, the script listens in 12-second windows, matches what it hears to the known lyrics, and places every line by weighing that against the song's steady pulse. Stretches where nobody sings become ♪. A three-minute song takes a few minutes.

**What listens.** The user's voice studio when it is set up and answering, else the best model installed on this machine; see [voice-studio.md](voice-studio.md). Run `engines.py` first to see what is ready. Speech models are large (about 500 MB or more), so ask before getting one.

**Better silences.** If the song has been split, add `--voice song-vocals.mp3`. The voice marks exactly where singing starts and stops, which helps with slow openings.

**Check before building.** Read the match report. A typical miss under half a second with every line heard is good. Over 1 second, or fewer than half the lines heard, means that section is a guess: say which one. Compare section starts with `breaks` from analyze_audio.py; agreement there is independent evidence. The `.draft.json` file is what the model heard. It is for matching, never the lyrics.

## 3. Build it

```
python scripts/build_reader.py t.json -o page.html --title "Name" --subtitle "..." [--layout one] [--meaning line|end]
```

Publish it as a private page if the session can, or send the file. Tell the user:
- Start the song and press Play together. **Words late** and **Words early** shift by half a second.
- Clicking a line or a ♪ jumps there. Space plays and pauses.
- **Set timing** fixes anything off: tap once as each line or ♪ begins. The numbers it copies can be made permanent with `--taps taps.json`.

## What may go on the page

Full words: traditional texts, the user's own songs, and new lyrics. For another modern song, put a short description of each section in your own words where the lines would go, with the ♪ stretches, and link to the published lyrics. New lyrics timed with `--like` are the natural way to sing along to a song the user loves.
