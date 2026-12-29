# From guide track to finished audio

The song is complete without this step. It adds a produced sound or a sung voice.

## Pick the route

Look at what this session and the user already have. Take the first that fits, and don't make the user install anything to get their song.

1. **Their own voice.** The best choice for a personal or devotional song. They sing over `-backing` on headphones, recorded on a phone or any audio app. Move the key first if the top note is a strain.
2. **A music tool connected to this session.** Read its description for whether it sings given lyrics, which languages it handles, its length limit, whether it accepts a melody or reference audio, and what it costs. If it spends credits or uploads a file, say so and get a yes.
3. **An app or generator the user has**, on their computer, their network or the web. Give them the prompt pack to paste. If they have a setup of their own that you can reach, use it as they have it.
4. **Nothing yet.** Look up what is current, since these tools change monthly: compare two or three on language, sung lyrics, melody input, price and rights to the output, with the date you checked. Don't recommend from memory.

A music app with the MIDI file is always open too: each part can be given real instruments.

A speech or voice-cloning tool speaks; it doesn't sing. Say so if the user expects a song from one.

## What generators do with your tune

Most write their own melody from the words and style, and ignore the one you wrote. Tell the user before they spend anything. To keep the tune, use a tool that accepts a melody or reference audio (give it `-guide`), a MIDI-based app, or a real singer.

## The prompt pack

Put each part in its own block:

- **Tags**: under 120 characters, comma-separated: genre, tempo, meter, main instruments, voice
- **Style**: 40 to 80 words: genre, instruments and when they enter, voice, energy from start to end, mix
- **Settings**: key, BPM, meter, language and length, for tools with separate fields. For 6/8, give the BPM the way that tool counts it
- **Lyrics**: `-lyrics.txt`, with section tags
- **Avoid**: what would spoil it, such as "no drum kit"

No artist names. Check the tool's current length limits, and shorten the style before the lyrics. Repeat odd meters in the style text, because generators drift to 4/4.

## Test small, then judge

- **Language first.** A listed language isn't always sung well. For Telugu, Hindi or Sanskrit, make one 20 to 30 second verse and have the user listen for wrong vowels before making the whole song. If native script is misread, try the transliteration, and the other way round.
- Make two or three takes and change one thing at a time. Keep the seed, if there is one, when testing a prompt change.
- Check each take against the lyrics: dropped lines, repeated lines, wrong words, wrong meter. With stem-and-frame installed, `analyze_audio.py` measures tempo and key.
- You can't hear the take. Report what was measured, and ask the user to choose.

Before publishing, the user should read the tool's current terms on commercial use, and label the song as AI-assisted where the platform asks.
