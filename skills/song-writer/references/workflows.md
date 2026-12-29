# Workflows for a sung song

Optional. They turn a finished song file into audio with a sung voice, on a computer that runs ComfyUI. The skill doesn't need them.

| Workflow | Model | Use for | Download |
|---|---|---|---|
| `sung-song` | ACE-Step 1.5 turbo | Telugu, Hindi, Sanskrit, English and about 45 more | 9.3 GB |
| `sung-song-flash` | ACE Music v1 Flash | Hindi, English and 28 more. Not Telugu or Sanskrit | 6.9 GB |

`song.py build` writes `-generator.json` with the lyrics, language, key, tempo, meter and length. Add the style and go:

```
python scripts/comfy.py run sung-song --url http://ADDRESS:8188 --settings SONG-generator.json --set style="..." --set seconds=25 -o takes
```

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

## Get a good take

- **One verse first.** Cut the lyrics to one verse and 20 to 30 seconds, and have the user listen to the words. A language on the list is not a promise that it sounds native.
- If native script is sung wrongly, try the transliteration as the lyrics with the same language code, and compare.
- It writes its own melody. The tune in the song file guides the key, tempo and meter only. To keep the tune, use a singer over `-backing`.
- The meter setting takes 2, 3, 4 or 6. For 5/8 or 7/8, say it twice in the style and count the beat in the result.
- Name the raga's notes in the style, since the key setting knows only major and minor. Check the notes afterwards.
- Make three takes with different seeds before changing the words of the style.

## VoiceStudio

If a VoiceStudio tool is connected, its `generate_music` uses ACE Music v1 Flash too, so the same languages apply, and it must be installed in the app first. Its speech tools speak; they don't sing.

## Rights

ACE-Step 1.5 is under the MIT license. ACE Music v1 Flash has its own community license, with conditions for larger businesses and for offering it as a service. Tell the user to read the current terms before publishing.
