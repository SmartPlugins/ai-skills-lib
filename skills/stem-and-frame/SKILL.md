---
name: stem-and-frame
description: Stem & Frame maps the hidden anatomy of music and motion, then helps make something new from it. Use when the user likes a song, bhajan, recitation, chant, poem reading or music video and wants to understand it or make something similar. Breaks it into music, vocals, recitation, lyrics and, for a video, theme and visuals, then writes ready-to-use briefs and prompts for a new version with new lyrics, and can build a karaoke-style read-along page or a lead sheet with words, notes and beats. Also use it to make a karaoke track, remove or isolate vocals, or pull the sound out of a video. Make sure to use this skill when the user shares a YouTube link, audio or video file, or lyrics and asks for the anatomy, attributes, details, key, tempo, raga, voice profile, style prompt or theme, or says recreate this, make one like this, same tune feel with new words, or what makes this song work, even if they never say analysis. Not for just saving a link or trimming a clip.
license: MIT
compatibility: Measuring needs either a browser tool that can run JavaScript in the page, or Python 3 with numpy plus ffmpeg for a file. Vocal splitting and timing from a recording use optional downloads, or a VoiceStudio app if the user has one. Without them it works from text and labels the gaps.
metadata:
  author: SmartPlugins - Arun Sashayala
  version: "0.1.3"
  repository: https://github.com/SmartPlugins/ai-skills-lib
---

# Stem & Frame

Map the hidden anatomy of music and motion, then generate your next creation.

Turn a song, recitation or music video the user likes into an anatomy they can build a new one from.

The main risk is invention. A model that cannot hear a track will still produce a confident BPM, raga or instrument list, and the user will build on it. So collect evidence first, and label where every claim came from:

- **Measured**: a script or tool result.
- **Stated**: the title, description, credits, captions or the user says so.
- **Estimate**: inferred. Say what would confirm it.
- **Unknown**: leave it unknown. A suggestion for the new version is fine, marked as a suggestion.

## 1. Scope

Work out which layers the user wants: music, vocals, recitation, lyrics, video. If they don't say, cover every layer the source has. Don't stop to ask; ask only if there is no usable source.

"Voice profile" can mean the singer's style in the track or the user's own voice. Default to the track, and say what recordings their own profile would need.

## 2. Gather evidence

**A link.** Open it in a browser tool. Plain page fetches of YouTube often fail. Read title, channel, date, length, description, credits, lyrics and chapters. On YouTube, `ytInitialPlayerResponse.videoDetails` holds these after a fresh page load; it goes stale if the page moves to another video. Then measure playback with [scripts/browser_probe.js](scripts/browser_probe.js); its header explains use. It keeps numbers, never audio. Don't download audio or video from streaming sites.

**An audio or video file.** Run:

```
python scripts/analyze_audio.py FILE [--start S --end S] [--json out.json]
```

**Voice and parts.** A full mix hides the voice, so its range is only an estimate and vibrato can't be read at all. When the user cares about vocals or instruments and has a file, offer to split it, as described in [references/stems.md](references/stems.md). The splitter is a 120 MB optional download, so ask first, and carry on without it if they decline. If the user already has separated tracks or a clean vocal, skip the splitting:

```
python scripts/split_song.py SONG                      voice alone, and a karaoke track
python scripts/analyze_stems.py FOLDER_OR_VOCAL_FILE
```

The second gives the voice's range, held notes, vibrato, slides, phrase lengths and breaths, and when each part plays. No script here can name an instrument. Give the user the relevant part of [references/listening-checklist.md](references/listening-checklist.md) and fold their answers in as Stated.

**Lyrics.** Take them from the description, the user, or captions. If the source has none, search the title in its own script as well as in English letters. A published text may differ from this recording, so say where it came from. Then count, rather than guess, the meter:

```
python scripts/lyric_meter.py lyrics.txt [--group 5]
```

It gives syllables per line for English and aksharas plus matras for Telugu, Hindi and Sanskrit. `--group` takes the number from `pulse_grouping` and shows whether each line fits the beat. When the lines fall neatly into that grouping, music and words confirm each other. If the user wants the lyrics themselves, another script, or their meaning in some language, use the verse-and-meaning skill for that part when it is installed. Automatic captions are unreliable for sung Indian languages; don't treat them as the lyrics.

**Video.** Take screenshots at the opening 3 seconds and at 8 to 12 points spread over the runtime, plus a few close together to judge cut speed. Describe only what the frames show.

**None of these work.** Use what the user pasted, mark the rest Unknown, and give them the prompt in [references/portable-prompt.md](references/portable-prompt.md) for a tool that can listen or watch.

### Reading the measurements

- Drums and bass drones pollute the key. Trust the `melody_notes` (above about 200 Hz) over the low notes.
- The same notes can fit several keys or ragas. When candidates are close, give both and a hum test ("which note feels like home?") instead of picking one.
- Tempo tools confuse half and double time. Report the likely one and its alternative.
- Read `pulse_grouping` before quoting a BPM. An odd groove often shows up as a strangely slow tempo: 57 BPM turned out to be 57 groups of five fast pulses, a khanda feel. Give the `project_setting` (such as 5/8 at 143 BPM) and put the meter in every prompt, because generators drift back to 4/4. In Indian terms 3 or 6 suggests tisra, 4 chatusra, 5 khanda and 7 misra; the full tala still needs an ear.
- `sections_30s` shows whether the home note or scale shifts. One best match for the whole song can hide that.
- `breaks` gives the stops and breaths; use them to mark sections, and check them against the lyric layout.
- Pitch tracks of a full mix jump octaves and follow instruments. Read the vocal range from sparse passages and call it an estimate unless the vocal is isolated.
- Instruments cannot be identified from these numbers. Credits or the user's ear can.
- If a second pass contradicts something already told to the user, say so plainly.

## 3. Write the anatomy

Use [references/song-brief.md](references/song-brief.md) for a song or recitation and [references/video-brief.md](references/video-brief.md) for a video. Use both for a music video. Drop sections outside the scope.

Each section is a table of attributes first, then a short paragraph only where it adds something the table can't. Lead with two sentences on what makes the piece work.

### Keep the writing plain

The user is going to build from this, so every sentence should help them make or check something. The test: if a sentence would be just as true of another song, cut it.

- Name the thing. "The voice drops to a near whisper at 1:00", not "a hauntingly intimate vocal journey".
- Skip praise and mood words standing in for facts: soulful, ethereal, captivating, timeless, rich tapestry, testament to, seamlessly blends, elevates, evokes.
- Skip stock shapes: "not just X but Y", three adjectives in a row, a rhetorical question, a closing line that sums up what was just said.
- Don't open with "This song is" or announce what is coming. Start with the finding.
- Say each fact once. If it is in the table, the paragraph uses it and doesn't restate it.
- Highlight with bold only, and sparingly: the one or two findings per section that most shape the new version, such as an odd meter or the home note. Bold the value, not the whole row or sentence. If nothing stands out, bold nothing. No emoji, colored markers or capitals for emphasis.
- State doubt once, with the check that would settle it, instead of hedging every line.
- The same goes for new lyrics: a concrete image over a stock one such as "light in the darkness" or "endless sky", unless the tradition calls for it.

## 4. Build the new version

If the user gave a new theme, write the new lyrics too. If they asked for lyrics but left the theme out, or left a placeholder such as "[theme]", choose a sensible one close to the original's spirit, say which, write the lyrics, and ask for theirs at the end. If they didn't ask for lyrics, finish the anatomy and offer them.

- Keep the abstract structure: section order, line lengths, rhyme pattern, density, refrain placement, emotional arc, tempo, mood.
- Make new: every line, hook, title, metaphor and the melody. Changing a few words of the original is a copy, not a new lyric.
- Check the new lyrics with `lyric_meter.py new.txt --compare original.txt`, and `--group` when the beat has a clear grouping. Fix lines marked CHECK and lines that cross a group, unless the stretch is deliberate.
- For Telugu, Hindi and Sanskrit, write in the native script, add a transliteration if useful, and ask a fluent speaker to check devotional or Sanskrit text.

## 5. Offer the read-along

When there are words to show, whether from the song or newly written, offer a read-along page: words that fill in time, ♪ for the music stretches, meaning beside each verse, no audio. The timing comes from the analysis above, so new lyrics can run on the original song's timing, and a song that isn't recorded yet can run on its planned beat. Follow [references/read-along.md](references/read-along.md). Build it only when the user wants it.

## 6. Offer the lead sheet

A lead sheet is the song on paper for a singer or player: each line's words, with the note and the number of beats under every syllable. It is optional. When the user asks for one, make it, and skip the parts of the anatomy it doesn't need. Otherwise, once there are words the user may use, offer it in the same line as the read-along, and make it only if they say yes.

Follow [references/lead-sheet.md](references/lead-sheet.md). It is a Markdown file unless they ask for another format. The notes must come from somewhere real: the user, a score or MIDI file, or a new tune written for the new words. No script here can write down a tune by listening, so without a source leave the notes out and say so.

## 7. Karaoke tracks and vocals

When the user wants the voice taken out, the music taken out, or the sound pulled from a video, go straight to [references/stems.md](references/stems.md); the full anatomy isn't needed. A karaoke track plus the read-along page makes a complete sing-along.

If the user has a VoiceStudio or OmniVoice app and wants the listening done there, see [references/voice-studio.md](references/voice-studio.md). It is optional, and everything works without it.

## 8. First sound or picture

If the user runs ComfyUI and wants to hear or see the brief, [references/workflows.md](references/workflows.md) has two optional workflows: new backing music, and a still in the look of the video. Offer them only when they have it.

## Rights and voices

- Style, tempo, scale, structure and theme are free to learn from. The recording, melody and lyrics usually belong to someone. If the user wants to publish a cover or reuse them, tell them to get permission or a license, and mention any terms in the description. Traditional texts may be public domain while a given recording is not.
- Don't paste the full original lyrics into the brief. Describe them, and quote a few words at most.
- Leave artist names out of generator prompts. Describe the voice instead.
- Voice cloning is for the user's own voice or one they have clear consent for.

## Reply

For a lead sheet, read-along or karaoke track asked for by itself, hand over that file as its reference describes. Otherwise give the brief, ending with the prompts. Then one or two lines: what to check by ear, and one next step. Before sending, reread the paragraphs and delete any that only repeat their table. Save it as a file or document only if the user wants to keep it.
