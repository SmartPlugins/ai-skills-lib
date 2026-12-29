---
name: song-writer
description: Song Writer writes complete original songs, with words, tune, chords and a guide track to sing over, in English, Telugu, Hindi, Sanskrit and other languages. Use when the user wants a new song, bhajan, lullaby, jingle, anthem, birthday or wedding song, or a tune for a poem or lyrics they already have, or wants to turn a brief, theme, memory or rough verse into something singable. Also use it to set words to a raga, tala, key or beat, fix lines that don't sit on the tune, add chords, change the key to suit a voice, or make a backing track, MIDI, lead sheet or prompt for a music generator. Make sure to use this skill for requests like write me a song about, compose a tune for this, put this poem to music, or help me finish my song, even if they only ask for lyrics. To analyse an existing recording or remove its vocals, use stem-and-frame. To explain or transliterate existing lyrics, use verse-and-meaning.
license: MIT
compatibility: Lyrics, checking, MIDI and lead sheets need only Python 3.9 or newer. Audio guide and backing tracks also need numpy, and ffmpeg for MP3. No music app, account or graphics card is required; a music generator is used only if the user has one.
metadata:
  author: SmartPlugins - Arun Sashayala
  version: "0.1.3"
  repository: https://github.com/SmartPlugins/ai-skills-lib
---

# Song Writer

Take an idea to a song someone can sing: words, a tune that fits them, chords, and a guide track to learn from.

You can't hear the result, so two things keep it honest. The script checks everything that can be counted: syllables against notes, bars, scale, range, breath. The user's ear judges the rest, so get a guide track to them early and change what they hear as wrong. Never say a melody sounds beautiful, catchy or moving.

## 1. Settle the brief

Work from what the user gave. Ask only for what would change the whole song, in one go, and at most three things: who or what it is about (one real detail is worth more than a mood), language, and who will sing it. Otherwise choose, and list your choices in a line at the end.

- **A brief from stem-and-frame**: take its meter, tempo, scale, section order, line lengths and voice. Write a new tune and new words; don't rebuild the original melody.
- **Words the user already has**: keep them. Fit the tune to the words, and show any wording change as a suggestion.
- **Lyrics only**: do step 2 and stop. Offer the tune in one line.
- **Nothing but a theme**: choose a form, tempo, key and meter that suit it, and say why in a few words.

For a singer whose range isn't known, stay within an octave and a third, A3 to C5 for a higher voice or A2 to C4 for a lower one, and offer to move it.

## 2. Write the words

Follow [references/lyrics.md](references/lyrics.md). Decide the one thing the song says and its hook line first, then the sections. Count, don't guess:

```
python scripts/lyric_meter.py lyrics.txt [--group 3]
```

Matching lines in matching verses should be within two syllables or matras, because they share a tune.

## 3. Write the tune

Follow [references/melody.md](references/melody.md) for the tune and chords, and [references/song-file.md](references/song-file.md) for the file. Start from [assets/example-english.txt](assets/example-english.txt) (letter notes, chords) or [assets/example-telugu.txt](assets/example-telugu.txt) (sargam, drone, 6/8) for the format only, not the tune.

```
python scripts/song.py check song.txt
```

Fix every `FIX`. Read every `CHECK` and either fix it or have a reason. Then sing each line in your head at tempo: does the stressed syllable or long vowel land on the strong beat or the longer note? The script can't check English stress.

## 4. Build and hand over

```
python scripts/song.py build song.txt -o outdir [--key E]
```

| File | For |
|---|---|
| `-guide` | learning the tune: a plain tone plays it over the backing |
| `-backing` | singing over |
| `.mid` | opening in any music app; the words are attached to the notes |
| `-lead-sheet.md` | words, notes, beats and chords |
| `-lyrics.txt` | pasting into a generator |
| `-generator.json` | the settings for a ComfyUI workflow |
| `-timeline.json` | stem-and-frame's `build_reader.py`, for a read-along page |

Send the guide and the lyrics first; offer the rest. Say plainly that the guide is a sketch for checking the tune, not a finished recording. Without numpy there is no audio: send the MIDI, and offer to install numpy.

Then ask for one round of listening notes: which line feels wrong, too high, too fast? Change the song file and rebuild. Keep every version the user liked under its own name.

## 5. Finished audio

When the user wants a produced track or a sung voice, follow [references/finished-audio.md](references/finished-audio.md). It picks the best route available: a music tool connected to this session, an app the user already has, or their own voice over the backing track. Write the prompt pack whichever route they take. For a user with ComfyUI or VoiceStudio, [references/workflows.md](references/workflows.md) has ready workflows; they are optional.

## Rights

- Everything is new: tune, words, title and hook. Don't write "in the style of" a named living artist; turn the request into tempo, instruments, voice and form. If a line or tune comes out close to a known song, change it.
- Don't put a modern song's words or melody into the song file, even to change the key. For their own practice of an existing song, stem-and-frame's karaoke route is the right one.
- Traditional texts (shlokas, old bhajans, folk songs) are free to set to a new tune. Keep the text exact, name the source, and say a modern arrangement of it may still be protected.
- Sing or clone a real person's voice only if it is the user's own or they have clear consent.
- For Telugu, Hindi and Sanskrit, ask a fluent speaker to check before sharing, and a teacher for ritual use.

## Reply

Lead with the title and one sentence on what the song says. Then the lyrics (with transliteration and meaning if not in the user's language), the key, tempo, meter and range in one line, the files, the choices you made, and the one place you most want them to listen. Don't explain the craft unless asked.
