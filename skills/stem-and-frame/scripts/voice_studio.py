#!/usr/bin/env python3
"""Optional link to a VoiceStudio (OmniVoice) app on this or another computer.

    python voice_studio.py setup --url http://192.168.1.50:3901     (asks for the PIN or key, hidden)
    python voice_studio.py check
    python voice_studio.py forget

When it is set up and answering, make_timeline.py uses it to listen to songs. When it isn't,
the work falls back to a model on this machine. Audio is sent only to the address given here.
Settings live in ~/.stem-and-frame/voice-studio.json. These variables override the file:
VOICE_STUDIO_URL, VOICE_STUDIO_PIN, VOICE_STUDIO_KEY. Standard library only.
"""
import argparse
import base64
import getpass
import io
import ipaddress
import json
import os
import socket
import sys
import urllib.error
import urllib.request
import uuid
import wave
from pathlib import Path
from urllib.parse import urlsplit

HOME = Path.home() / ".stem-and-frame"
FILE = HOME / "voice-studio.json"


class StudioError(Exception):
    pass


def settings():
    s = {}
    if FILE.exists():
        try:
            s = json.loads(FILE.read_text(encoding="utf-8"))
        except ValueError:
            print(f"note: {FILE} is not readable, so it is ignored", file=sys.stderr)
    for key in ("url", "pin", "key"):
        value = os.environ.get("VOICE_STUDIO_" + key.upper())
        if value:
            s[key] = value
    return s if s.get("url") else None


def clean_url(url):
    """Accept the plain address, or the /mcp/ or /v1 one, and refuse to send audio openly over the internet."""
    p = urlsplit(url if "://" in url else "http://" + url)
    if p.scheme not in ("http", "https") or not p.hostname:
        raise StudioError("Give an address such as http://192.168.1.50:3901")
    if p.scheme == "http":
        try:
            found = {ipaddress.ip_address(i[4][0].split("%")[0]) for i in socket.getaddrinfo(p.hostname, None)}
        except OSError:
            raise StudioError(f"Can't find {p.hostname} on this network")
        tailnet = ipaddress.ip_network("100.64.0.0/10")
        if not all(ip.is_private or ip.is_loopback or ip.is_link_local or (ip.version == 4 and ip in tailnet) for ip in found):
            raise StudioError("That is a public address without https. Use the home network address, or https.")
    return f"{p.scheme}://{p.netloc}"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):      # a redirect could carry the PIN or the song elsewhere
        return None


OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect)


def wav_bytes(samples, rate=16000):
    import numpy as np
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes((np.clip(samples, -1, 1) * 32767).astype("<i2").tobytes())
    return out.getvalue()


class Studio:
    def __init__(self, s):
        self.url = clean_url(s["url"])
        self.head = {"X-OmniVoice-Client-Id": "stem-and-frame"}
        if s.get("pin"):
            self.head["X-OmniVoice-Pin"] = str(s["pin"])
        if s.get("key"):
            self.head["Authorization"] = "Bearer " + s["key"]
        self.session = None
        self.route = None          # "http" gives word times, "mcp" gives text only
        self.audio_arg = None

    def send(self, path, body=None, headers=None, timeout=20):
        req = urllib.request.Request(self.url + path, data=body, headers={**self.head, **(headers or {})})
        try:
            with OPENER.open(req, timeout=timeout) as r:
                return r.read().decode("utf-8", "replace"), r.headers
        except urllib.error.HTTPError as e:
            hint = " Check the PIN or key." if e.code in (401, 403) else ""
            raise StudioError(f"{path} answered {e.code}.{hint}")
        except (OSError, ValueError) as e:
            raise StudioError(f"no answer from {self.url} ({getattr(e, 'reason', e)})")

    # MCP over streamable HTTP
    def rpc(self, method, params=None, notify=False, timeout=30):
        msg = {"jsonrpc": "2.0", "method": method, "params": params or {}}
        if not notify:
            msg["id"] = uuid.uuid4().hex
        head = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
        if self.session:
            head["Mcp-Session-Id"] = self.session
        text, got = self.send("/mcp/", json.dumps(msg).encode(), head, timeout)
        self.session = got.get("Mcp-Session-Id") or self.session
        if notify:
            return None
        lines = [l[5:].strip() for l in text.splitlines() if l.startswith("data:")] or [text]
        for line in lines:
            try:
                reply = json.loads(line)
            except ValueError:
                continue
            if reply.get("id") == msg["id"]:
                if "error" in reply:
                    raise StudioError(f"MCP {method}: {reply['error'].get('message')}")
                return reply["result"]
        raise StudioError(f"MCP {method} gave no usable reply")

    def open_mcp(self):
        self.rpc("initialize", {"protocolVersion": "2025-03-26", "capabilities": {},
                                "clientInfo": {"name": "stem-and-frame", "version": "0.1"}})
        self.rpc("notifications/initialized", notify=True)
        tools = {t["name"]: t for t in self.rpc("tools/list").get("tools", [])}
        fields = list(tools.get("transcribe", {}).get("inputSchema", {}).get("properties", {}))
        self.audio_arg = next((f for f in fields if "base64" in f.lower() or "b64" in f.lower()), None)
        if not self.audio_arg:
            raise StudioError("the MCP server has no transcribe tool that takes audio")
        self.lang_arg = next((f for f in fields if f in ("language", "lang")), None)

    def by_http(self, wav, lang, timeout):
        edge = uuid.uuid4().hex
        part = lambda name, value: f'--{edge}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode()
        body = b"".join([part("model", "whisper-1"), part("language", lang), part("response_format", "verbose_json"),
                         part("timestamp_granularities[]", "word"), part("timestamp_granularities[]", "segment"),
                         f'--{edge}\r\nContent-Disposition: form-data; name="file"; filename="part.wav"\r\nContent-Type: audio/wav\r\n\r\n'.encode(),
                         wav, f"\r\n--{edge}--\r\n".encode()])
        text, _ = self.send("/v1/audio/transcriptions", body, {"Content-Type": f"multipart/form-data; boundary={edge}"}, timeout)
        try:
            d = json.loads(text)
        except ValueError:
            raise StudioError("transcription reply was not JSON")
        pieces = d.get("words") or [w for s in d.get("segments") or [] for w in s.get("words") or []] or d.get("segments") or []
        timed = [(float(p["start"]), float(p["end"]), p.get("word") or p.get("text") or "") for p in pieces
                 if p.get("start") is not None and p.get("end") is not None]
        return d.get("text", ""), timed

    def by_mcp(self, wav, lang, timeout):
        args = {self.audio_arg: base64.b64encode(wav).decode()}
        if self.lang_arg:
            args[self.lang_arg] = lang
        r = self.rpc("tools/call", {"name": "transcribe", "arguments": args}, timeout=timeout)
        text = " ".join(c.get("text", "") for c in r.get("content", []) if c.get("type") == "text")
        if r.get("isError"):
            raise StudioError("transcribe failed: " + text[:200])
        try:
            d = json.loads(text)
            if isinstance(d, dict):
                if d.get("error"):
                    raise StudioError("transcribe failed: " + str(d["error"])[:200])
                text = d.get("text") or d.get("transcript") or d.get("transcription") or ""
            elif isinstance(d, str):
                text = d
        except ValueError:
            pass
        return text, []

    def connect(self):
        """Find a route that works. A half second of silence proves it end to end."""
        import numpy as np
        quiet, why = wav_bytes(np.zeros(8000, "f4")), []
        for route in ("http", "mcp"):
            try:
                if route == "http":
                    self.by_http(quiet, "en", 90)
                else:
                    self.open_mcp()
                self.route = route
                return self
            except StudioError as e:
                why.append(f"{route}: {e}")
                if "no answer" in str(e):
                    break
        raise StudioError("; ".join(why))

    def transcribe(self, samples, lang):
        wav = wav_bytes(samples)
        return self.by_http(wav, lang, 300) if self.route == "http" else self.by_mcp(wav, lang, 300)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=["setup", "check", "forget"])
    ap.add_argument("--url")
    a = ap.parse_args()
    if a.action == "forget":
        FILE.unlink(missing_ok=True)
        print("Voice studio settings removed. Work will run on this machine.")
        return 0
    if a.action == "setup":
        if not a.url:
            ap.error("setup needs --url")
        s = {"url": a.url}
        try:
            s["url"] = clean_url(a.url)
        except StudioError as e:
            sys.exit(str(e))
        if sys.stdin.isatty():
            secret = getpass.getpass("Share PIN or API key (hidden; Enter for none): ").strip()
            if secret:
                s["pin" if secret.isdigit() and len(secret) <= 8 else "key"] = secret
        HOME.mkdir(exist_ok=True)
        FILE.write_text(json.dumps(s), encoding="utf-8")
        os.chmod(FILE, 0o600)
        print(f"Saved for {s['url']}.")
    s = settings()
    if not s:
        print("Voice studio is not set up. Work will run on this machine.")
        return 1
    try:
        st = Studio(s).connect()
    except StudioError as e:
        print(f"Voice studio is not usable, so work will run on this machine. Reason: {e}")
        return 1
    print(f"Voice studio is ready at {st.url}, " + ("with word times." if st.route == "http" else "over MCP (text only; timing is worked out from 12-second pieces)."))
    return 0


if __name__ == "__main__":
    sys.exit(main())
