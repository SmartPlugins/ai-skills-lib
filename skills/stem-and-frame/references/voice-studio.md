# Voice studio (optional)

A user may run VoiceStudio, formerly OmniVoice, on this or another computer. When it is set up, make_timeline.py hands it the listening. When it isn't set up, is switched off, or stops partway, the work carries on with the best model for this machine. Nothing else changes, so never hold up a task over it.

## Set it up once

The user runs this in their own terminal, because it asks for the PIN or key with the typing hidden. Don't ask for either in chat, and don't type it for them.

```
python scripts/voice_studio.py setup --url http://ADDRESS:PORT
python scripts/voice_studio.py check
python scripts/voice_studio.py forget
```

- Same computer: `http://127.0.0.1:3900`, no PIN.
- Another computer at home: in the app, Settings, Sharing, Local network. Use the address, port and PIN it shows; the shared port can differ from 3900. That computer has to be awake with the app open.
- Away from home: a private network such as Tailscale, or an https address. Plain http to a public address is refused, since the song and PIN would travel unprotected.

## How it connects

It tries the app's transcription address first, which gives word times. If that isn't there, it speaks MCP to the same app and uses its `transcribe` tool, which returns words without times; the script then sends 12-second pieces and places the words itself. The script is the MCP client, so audio never passes through the conversation.

If this session also has the studio's MCP tools connected, use `check_health` to see whether it is up, and `generate_speech` or `list_voices` when the user wants a line spoken in their own voice. It speaks; it doesn't sing.

Vocal splitting stays on this machine: the app's public documentation lists no separate splitting tool.

## What this machine would use instead

`python scripts/engines.py` prints it. In short:

| Machine | Engine | Model |
|---|---|---|
| Apple silicon | mlx-whisper | large-v3-turbo, or small under 8 GB memory |
| NVIDIA, 6 GB or more | faster-whisper | large-v3-turbo |
| NVIDIA, 4 to 6 GB | faster-whisper | medium |
| Anything else, 6 GB memory or more | sherpa-onnx | turbo |
| Under 6 GB | sherpa-onnx | small |

If the best fit isn't installed but another is, the installed one is used. If none is, tell the user the size and ask before `engines.py --get whisper`. If they'd rather not, time the page from the beat and use Set timing.
