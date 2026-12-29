# Karaoke tracks and splitting a song

`split_song.py` takes the voice out of the music, or the music out from behind the voice. It works on audio and video files the user has. Don't download songs from streaming sites for it.

| The user wants | Command |
|---|---|
| A karaoke track and the voice alone | `split_song.py song.mp3` |
| Karaoke with a faint guide voice | `split_song.py song.mp3 --keep karaoke --guide 15` |
| Karaoke that still has a faint voice, redone harder | `split_song.py song.mp3 --keep karaoke --strength strong` |
| Only the voice | `split_song.py song.mp3 --keep vocals` |
| The video with karaoke sound | `split_song.py clip.mp4 --video` |
| Only the sound from a video | `split_song.py clip.mp4 --keep soundtrack` |

The default needs `pip install sherpa-onnx` and two small models, 120 MB together: ask, then `engines.py --get splitter`. It needs no graphics card and takes about twice as long as the song. One splitter alone leaves a ghost of the voice, mostly echo and breath; the second removes most of it. `--strength light` skips the second when speed matters more. Results are named after the source, and the source isn't touched.

Speech recognition finding no words is not proof that the voice is gone: people hear a ghost long after software stops recognizing it. Ask the user to listen on headphones, and offer `strong` if they hear any. `strong` can make the music dip slightly where the voice was. A flute or violin that shadows the singer can lose a little body either way. A chorus usually leaves with the lead voice.

**Use it in the analysis.** `analyze_stems.py song-vocals.mp3` then measures the voice itself: range, held notes, vibrato, slides, breaths. Those rows become Measured instead of Estimate. Extreme notes at either end may still be leaks, so lead with the comfortable range. `make_timeline.py --voice song-vocals.mp3` uses it to find exactly where nobody sings.

## Four parts instead of two

For drums, bass, voice and the rest, Demucs is free but large, and downloads a model on first use. Ask first. The maintained version is [adefossez/demucs](https://github.com/adefossez/demucs).

```
python -m pip install -U demucs
python -m demucs song.mp3
python scripts/analyze_stems.py separated/htdemucs/song
```

- The parts are built around band music, not Indian instruments. Expect tabla and mridangam mostly in `drums`, though their ringing tones can leak into `bass` or `other`. Flute, veena, violin, harmonium and tanpura share `other`.
- `plays` shows when a part is present. It is evidence for entries and exits, not for which instrument it is.
- `split_song.py --engine demucs` uses it for the karaoke track too.

## Rights

A karaoke track made from someone's recording is still their recording. Practice at home is one thing; posting it, performing over it for money or releasing a cover on it needs permission. For something to publish, make a new backing track from the style prompt.

## The user's own voice

`analyze_stems.py my_voice.wav` works on a clean solo recording. Compare its comfortable range with the song's and suggest a key: move the song by the gap between the two middle notes, then check that both ends still fit.
