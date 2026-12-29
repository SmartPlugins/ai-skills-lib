# Lead sheet

The song on paper: sections with their times, and under each line a table of syllables, notes and beats. Make it when the user asks for one or accepts the offer.

## 1. Decide what may go on it

| The song | What the sheet holds |
|---|---|
| The user's own song, or new words with a new tune | Everything |
| A traditional text | The full words. The tune only if it is traditional too, or new |
| Someone else's modern song | Key, meter, tempo, section times and a short description of each section in your own words. No full lyrics and no written-out melody. Offer a full sheet for a new version, or a link to the published one |

## 2. Find the notes

Use the first that applies, and put it on the `basis:` line so a reader knows what to trust.

1. **The user gives them**: sargam, note names, a score, or a MIDI file. Copy them exactly. Where they don't fit the words or the bars, don't adjust them: put `?:1` where the beats are missing, send the sheet as a draft, and ask about that spot.
2. **The new version needs a tune**: if the song-writer skill is installed, let it write the tune. If not, write a new one in the anatomy's scale, meter and range: mostly steps, long vowels on longer notes, a rest to breathe at each line end. It must not follow the original melody. Say it is unheard until someone sings it.
3. **Neither**: leave out `notes:`. The sheet then shows words, sections and times. Say what would fill it: the notes, a MIDI file, or a yes to a new tune.

Don't turn `melody_notes` or a pitch track into notes for each syllable. They show which notes a song uses, not which syllable gets which.

Key, scale, tempo and meter come from the analysis or the user. Leave out any that are unknown; the script prints only what it is given. An estimate, such as one of two likely ragas, goes on the `basis:` line too.

## 3. Write the song file

```
title: Vaana Chinuku
key: D
scale: mohanam
sa: D4
tempo: 150
meter: 6/8
count-in: 1
basis: New tune, written for these words. Not yet sung.

[Intro]
music: 2 bars

[Refrain]
words: వాన చినుకు రాలె నేడు
say: vaana chinuku raale nedu
notes: G3:2 P:1 D2:1 P:1 G3:1 | P:2 G3:1 R2:2 S:.5 _:.5

[Verse 1 @ 0:34]
...
[Refrain 2]
```

- `notes:` is `pitch:beats`, one note for each syllable. `~P:1` holds the same syllable onto another note, `_:1` is a rest, `?:1` is a gap to ask about, `|` is a bar line and is checked. Lengths can be `.5` or `1/3`. One beat is the bottom number of the meter.
- Pitches are sargam (`S R1 G3 M1 P D1 N3`, with `,` for the octave below and `'` for the octave above) or letters (`F#4`). Use sargam for Indian music, letters otherwise, or what the user reads. Sargam needs `sa:`.
- Indian scripts split into syllables by themselves. Split other words with hyphens: `lan-tern`. A real hyphen is `--`.
- `say:` is the line in English letters, for words in another script. `meaning:` is optional; add it when asked. `chords:` takes one bar between each `|`.
- `music:` is a stretch without singing. `about:` describes a section in your own words. For someone else's modern song, use only `about:` lines and times.
- `@ 0:34` gives a time read from the recording, which wins over the counted one. Without it, times are counted from the tempo.
- An empty section repeats the earlier one of that name, printed in full so nobody has to turn back. `[Refrain 2]` repeats `[Refrain]`.

The song-writer skill's files use the same lines. Add `sa:` to one in sargam; song-writer prints Sa itself and doesn't take `sa:`, `basis:`, `about:` or `@`.

## 4. Build and check

```
python scripts/lead_sheet.py song.txt -o "Song name - lead sheet.md"
```

Each `FIX` stops the build: a syllable without a note, or a line that doesn't fill its bars. Read the `note` lines: compare the notes used with the scale, and any marked time with the counted one. If Python isn't available, write the same layout by hand and count each line twice.

Each line comes out like this:

```
## Refrain  (0:12)

**దాటించవా హనుమ భయసాగరం**

*daatinchavaa hanuma bhayasaagaram*

| దా | టిం | చ | వా | హ | ను | మ | భ | య | సా | గ | రం |   |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S | R1 | G3 | M1 | P | M1 | G3 | M1 | G3 | R1 | S | R1 | rest |
| 2 | 2 | 1 | 2 | 1 | 1 | 1 | 1 | 1 | 2 | 1 | 4 | 1 |
```

## 5. Another format

Only when asked. Build the Markdown first, then convert it with whatever the session has for PDF, Word or a web page. Use landscape or smaller type so the longest line's table stays on one row, use a font that has the script, and look at a page before sending it: Indian letters often come out as boxes. For MIDI or a guide track, use the song-writer skill if it is installed.

## Hand over

Send the file. In the reply, give the key, meter, tempo and length in one line, where the notes came from, and the one line most worth singing through first. With no notes on the sheet, say where the times and key came from, and which to check, instead. Ask a fluent speaker to check Telugu, Hindi or Sanskrit words that are new.
