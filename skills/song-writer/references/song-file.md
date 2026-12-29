# The song file

Plain text. Settings first, then sections. A line starting with `#` is ignored.

```
title: Three Whistles
key: D
scale: major
tempo: 88
meter: 4/4

[Verse 1]
words: Steam on the win-dow, ra-di-o low
notes: F#4:1 F#4:.5 E4:.5 F#4:1 A4:1 | G4:.5 F#4:.5 E4:1 D4:1.5 _:.5
chords: D | G

[Chorus]
...
[Verse 2]
...
[Chorus]
```

An empty section repeats the earlier one with the same name.

## Settings

| Setting | Meaning | If left out |
|---|---|---|
| `key` | home note, or Sa | C |
| `scale` | a name from `song.py scales`, or the notes: `S R2 G3 P D2` | major |
| `tempo` | beats a minute, counting the bottom number of the meter. In 6/8 that is eighth notes, so a sway of 50 a minute is `150` | 90 |
| `meter` | such as 4/4, 3/4, 6/8, 5/8, 7/8 | 4/4 |
| `notation` | `letters` (F#4) or `sargam` (G3) | letters |
| `range` | the singer's lowest and highest note, `A3-D5` | not checked |
| `groove` | how the bar divides, such as `3+2`; or `none` for free rhythm | a usual split |
| `drone` | sargam notes such as `S P` or `S M1`; or `none` | drone only when there are no chords |
| `count-in` | bars before the start | 1 |
| `feel`, `style`, `language` | notes for people and generators | |

## Lines

- `words:` starts a sung line. Split English and transliterated words into syllables with hyphens: `win-dow`. A real hyphen is `--`. Indian scripts split themselves, one note per akshara; add a hyphen only to force a split.
- `music:` starts a line without singing. Write `music: 2 bars`, or leave it empty and give `chords:` or `notes:`.
- `notes:` is `pitch:beats`. No length means 1 beat. Fractions work: `:.5`, `:1/3`. `|` marks a bar line and is checked.
  - `_:1` is a rest.
  - `~A4:.5` holds the same syllable onto another note.
  - Sargam: `S R1 R2 R3 G1 G2 G3 M1 M2 P D1 D2 D3 N1 N2 N3`. `'` is an octave up, `,` an octave down: `S'`, `N3,`. A bare `R` works when the scale has only one.
  - Sa is placed between F3 and E4, and printed on the lead sheet.
- `chords:` one bar between each `|`. Two chords in a bar share it equally unless timed: `A:2 D:2`. `-` is no chord.
- `say:` a transliteration and `meaning:` a translation, shown on the lead sheet and read-along page.

Each line must fill whole bars. For a pickup, start the line with a rest that fills the bar up to it, or put the pickup note at the end of the line before.

## Messages

`FIX` stops the build: counts, bars or names don't agree. `CHECK` doesn't: note outside the scale, wide range, big jump, no room to breathe, too many syllables a second, a long vowel on a short note, verses of unequal length.
