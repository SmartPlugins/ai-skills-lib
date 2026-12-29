---
name: verse-and-meaning
description: Verse & Meaning gets the words of a song, bhajan, stotram, shloka, poem or recitation and explains them, asking separately which script to show the lyrics in, which language to give the meaning in and which layout to use, such as side by side. Use when the user wants lyrics, a transcription, a transliteration (such as Telugu or Sanskrit in English letters), a translation, a word-by-word meaning, the story behind a verse, help pronouncing it, to hear it recited, or a verse card to print or share, from a link, audio file, photo, pasted text or just a title. Make sure to use this skill for requests like what does this song say, give me the lyrics and meaning, write this in Telugu script, or explain this shloka in English, even if they name only one language. For tempo, raga, vocal style or making a similar song, use stem-and-frame instead.
license: MIT
compatibility: Works from text alone. Python 3 runs the script converter. Finding a published text needs web access, and drafting words from audio needs a transcription tool.
metadata:
  author: SmartPlugins - Arun Sashayala
  version: "0.1.3"
  repository: https://github.com/SmartPlugins/ai-skills-lib
---

# Verse & Meaning

Give someone the words of a piece in letters they can read, and its meaning in a language they think in. Script and language are two different choices: a person may read Sanskrit in Telugu script and want the meaning in English.

## 1. Ask how they want it

Ask these together, with a question card if there is one. If the card holds only four questions, send question 5 right after. Skip whichever the user has already answered, and never assume the script answers the language.

1. **How should the lyrics appear?** Original script; the original words in another script (name which, English letters included); or two scripts together.
2. **Which language should the meaning be in?** English, Telugu, Hindi, or another.
3. **Which layout?**
   - **Side by side** (default): words on the left, meaning on the right
   - **One column**: words and meaning in a single column, easier on a phone
4. **Where should the meaning go?**
   - **Verse by verse** (default): one flowing meaning for each whole verse
   - **Line by line**: each line with its own meaning
   - **At the end**: all the lyrics first, then all the meanings. One column only; it suits singing and recitation

5. **Do you want a transcription too?** Ask only when there is a recording (a link, audio or video).
   - **No, just the lyrics and meaning** (default)
   - **Timed transcription**: what is actually sung, line by line with times, repeats included, and ♪ for the music stretches
   - **Read-along page**: the transcription as a karaoke-style page, with words that fill in time and no audio

List the default first in each. Someone who picks "side by side" and "at the end" wants clean lyrics, so use one column and say so.

If the user shares a page or screenshot whose layout they like, that answers questions 3 and 4: copy its arrangement, including whether the meaning goes by line or by verse.

"Lyrics in English" is ambiguous. It can mean the original words in English letters or a translation. The first question settles it, so word the options with an example from the piece.

Start finding the text while waiting if possible. If nobody can answer, use the original script with English letters, give the meaning in the language the user writes in, and lay it out side by side, verse by verse. Switch to one column, still verse by verse, only when the lines are too long for columns. Say what you chose in one line. Offer the other layouts at the end.

A translation that can be *sung* to the tune is a separate job: new words fitted to the meter. Offer it only if they want to sing it, and use stem-and-frame's lyric meter script if that skill is installed.

## 2. Find the words

Use the best source available, and name it in the reply:

1. **Text the user gave**: pasted, or visible in a photo or file. Don't fill in lines that aren't there. When it is a traditional text, compare it with a published copy and list any misspelled or missing words, saying which are errors and which are accepted variants.
2. **A published text**: the description, the artist's page, or a reputable lyrics or scripture site. Search the title in its own script as well as in English letters. Compare two sources when they differ, and note variant readings. The recording may skip, repeat or change lines.
3. **A transcription from audio**: last choice. Sung Telugu, Hindi and Sanskrit are often misheard, and the errors look like real words. If the tool uploads the file or spends credits, ask first. Label the result a draft, mark doubtful words with `[?]`, and ask the user to check those against timestamps.

If words can't be recovered, leave a gap marked `[unclear]`. An invented line in a prayer is worse than a gap.

## 3. Check what may be shown in full

| The piece | What to give |
|---|---|
| Traditional or scriptural, or published before 1929 | Full text, full meaning |
| The user's own writing | Full text, full meaning |
| Text the user pasted, or a page they photographed | Work on the text they gave, and add none of the missing lines |
| Any other modern song | Meaning section by section in your own words, a few quoted words at most, and a link to an authorized or published page for the lyrics |

Many devotional songs sound ancient but are recent, so check rather than assume. When the date or author can't be settled, treat the piece as modern and say why. For the last row, don't work around the limit with a line-by-line translation, a transliteration or a few lines at a time. Say it once, plainly, and make the explanation good.

A traditional text can still have a modern translation. Write your own instead of copying a published one.

## 4. Convert the script

Use the converter for Indian scripts, since doing this by eye drops vowel lengths and conjuncts:

```
python scripts/transliterate.py text.txt --to telugu
python scripts/transliterate.py text.txt --to english [--style scholarly] [--hindi]
```

It reads and writes Telugu, Devanagari, Kannada, Malayalam and Gujarati, and writes English letters. `--hindi` drops the silent final a (राम as Ram). Read the result once: names and Hindi words may need a small fix. It doesn't read English letters, because they don't record long vowels or retroflex sounds; for that, find the text in its own script.

## 5. Explain the meaning

Follow [references/output-format.md](references/output-format.md), which shows each layout.

- Translate the sense, not word order. If a line has two readings, give both.
- For Sanskrit and older Telugu, split sandhi and compounds and give word meanings, because that is where readers get stuck.
- Keep three things apart: what the words say, what tradition says about them, and your interpretation.
- Explain names, epithets and stories the verse assumes the reader knows. Look up a story you aren't sure of.
- Treat every faith's text with the respect its own readers would use. Where schools read a verse differently, say so without ranking them.
- For recitation, point out the long vowels, aspirates and pauses that change meaning. Suggest a teacher or fluent speaker for ritual use.

## 6. Transcription and read-along

Lyrics are the published words. A transcription is what this recording does: repeats, skipped lines, changed words, and where the music plays alone. Keep the two apart, and note where they differ.

A timed transcription looks like this:

| Time | Sung |
|---|---|
| 0:00 | ♪ Intro |
| 0:13 | line |
| 1:18 | ♪ Interlude |

The times must come from the recording. If the stem-and-frame skill is installed, use its `make_timeline.py`, which matches the known lyrics to the audio, and its references/read-along.md for the page. Without it, use any transcription tool that gives times, or say that the timing can't be done here. Never estimate times and present them as heard. Say which sections matched poorly.

The limits in section 3 apply. For a modern song by someone else, the transcription lists the sections with their times and what each one says in your own words, plus the ♪ stretches, not the words themselves.

## 7. Hear it, or make a card

When the user asks to hear the verse recited, or wants it on a picture to print or share, follow [references/workflows.md](references/workflows.md). Both are optional extras, and the card works without any other app.

## 8. Reply

Lead with one or two sentences on what the piece says. Then the verses and meanings, then a short closing note: source, anything uncertain, and the rights position if it limited the answer. Save it as a file or document only if the user wants to keep or print it.
