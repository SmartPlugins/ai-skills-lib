# Reciting a verse, and verse cards

Optional extras, made only when the user asks. The skill doesn't need them.

## Hear the verse

If a voice tool is connected (VoiceStudio's `generate_speech`, or another that lists the language):

1. Give it the original script, never the transliteration, with the language code: `te`, `hi`, `sa`.
2. One line at a time, slower than normal (0.8 to 0.9), with a pause at each half line.
3. Listen back with speech recognition if there is any, and compare with the text. That catches dropped words, not a wrong accent.
4. Say what it is: a computer voice, useful for following the words. For Vedic accents, ritual use or a chant's tune, learn from a teacher or a trusted recording.

Use the user's own voice, or one whose owner agreed. If the tool stores the audio, sends it away or costs credits, say so first.

## Make a verse card

1. Make a picture without words with the `verse-background` workflow below, or use one of the user's.
2. Put the verse in a text file, with `---` between the verse, transliteration, meaning and source.
3. `python scripts/verse_card.py verse.txt --image picture.png --place bottom -o card.html`
4. Open it and check every letter against the text.

Never ask an image model to write the verse: it misspells Indian scripts. Without a picture the script makes a plain card. The rules in SKILL.md on what may be shown in full apply to cards too.

For the picture, ask for a scene with a calm empty area where the words go, and "no text". Keep to objects and places, such as a lamp, a river at dawn or temple steps, unless the user wants a deity shown; then follow that tradition's usual form.

| Workflow | Model | Download |
|---|---|---|
| `verse-background` | Z-Image Turbo | 19.3 GB, or about 11 GB for the int8 files |

## Run one

`python scripts/comfy.py list` shows every setting. Then use whichever fits:

| What there is | Do |
|---|---|
| A ComfyUI tool connected to this session | `comfy.py fill NAME --set ... -o ready.json`, check the graph with that tool, then queue it there |
| A ComfyUI address this machine can reach | `comfy.py check NAME --url http://ADDRESS:8188`, then `comfy.py run` with the same settings and `-o outdir` |
| The user runs it themselves | `fill`, and send them the file to open in ComfyUI |

- ComfyUI has no password of its own. Use a home or Tailscale address; the script refuses plain http to a public one.
- **Look before queueing.** If something is already running, wait or ask. Never cancel a job you didn't start.
- **Models are large.** `check` lists what is missing, with sizes and links. Say the size and get a yes before downloading anything to the user's machine. If a connected tool can't fetch it, give them the links and folders.
- On a computer with 16 GB of memory, run one thing at a time and expect minutes, not seconds. A voice app and ComfyUI can starve each other.
