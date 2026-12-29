# Workflows from a brief

Optional. They make a first sound or picture from a finished brief, on a computer that runs ComfyUI. The skill doesn't need them.

| Workflow | Makes | Model | Download |
|---|---|---|---|
| `instrumental` | new backing music in the brief's tempo, key and meter, no voice | ACE-Step 1.5 turbo | 9.3 GB |
| `video-frame` | one still in the look of a video brief | Z-Image Turbo | 19.3 GB, or about 11 GB for the int8 files |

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

## From the brief to the settings

**`instrumental`**: style is the brief's style prompt, with the avoid list turned into positives. `bpm` is the project setting's quarter notes (143 for 5/8 at 143). `timesignature` takes 2, 3, 4 or 6; for 5 or 7 leave it at the nearest, name the meter twice in the style, and check the result with `analyze_audio.py`, because it may drift to 4/4. `keyscale` is the home note with major or minor; name a raga's notes in the style.

**`video-frame`**: prompt from the video brief's subject, setting, light, color, lens and framing. Make one frame, agree the look, then make the others with the same wording and seed.

Feed them the brief, not the original. Don't put an artist's name in a prompt, don't recreate a real frame, a real person or a known character, and don't load someone else's recording.

To write new words with a sung voice, use the song-writer skill, which has its own workflows.
