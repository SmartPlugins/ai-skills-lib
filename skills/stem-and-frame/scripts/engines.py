#!/usr/bin/env python3
"""Choose what listens to a song: the voice studio first, then the best fit for this machine.

    python engines.py                    what this machine can run, and what it would use
    python engines.py --get whisper      download the sherpa-onnx speech model that fits (ask the user first)
    python engines.py --get splitter     download the two vocal splitters for split_song.py, 120 MB (ask first)

Nothing is downloaded unless --get is given.
"""
import argparse
import ctypes
import importlib.util
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import urllib.request
from pathlib import Path

import voice_studio

MODELS = voice_studio.HOME / "models"
RELEASE = "https://github.com/k2-fsa/sherpa-onnx/releases/download/"
SPLITTER = "UVR-MDX-NET-Voc_FT.onnx"           # finds the voice, 67 MB
CLEANER = "UVR-MDX-NET-Inst_Main.onnx"          # finds the music, 53 MB; the two together leave far less ghost
SHERPA = {"turbo": 512, "small": 610}          # approximate download in MB


def memory_gb():
    try:
        if hasattr(os, "sysconf") and "SC_PHYS_PAGES" in os.sysconf_names:
            return os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") / 2**30
        class Status(ctypes.Structure):
            _fields_ = [("size", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(n, ctypes.c_ulonglong) for n in "abcdefg"]
        s = Status(ctypes.sizeof(Status))
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s))
        return s.a / 2**30
    except Exception:
        return 0.0


def machine():
    gpu = 0.0
    if shutil.which("nvidia-smi"):
        try:
            out = subprocess.run(["nvidia-smi", "--query-gpu=memory.total", "--format=csv,noheader,nounits"],
                                 capture_output=True, text=True, timeout=10).stdout.split()
            gpu = max((float(v) for v in out if v.replace(".", "").isdigit()), default=0) / 1024
        except (OSError, subprocess.SubprocessError):
            pass
    return {"system": platform.system(), "apple_silicon": platform.system() == "Darwin" and platform.machine() == "arm64",
            "memory_gb": round(memory_gb(), 1), "nvidia_gb": round(gpu, 1), "cores": os.cpu_count() or 1}


def has(module):
    return importlib.util.find_spec(module) is not None


def sherpa_folder(size):
    return MODELS / f"sherpa-onnx-whisper-{size}"


def options(m):
    """Engines that suit this machine, best first."""
    out = []
    ram = m["memory_gb"] or 8
    if m["apple_silicon"]:
        size = "large-v3-turbo" if ram >= 8 else "small-mlx"
        out.append({"engine": "mlx", "model": f"mlx-community/whisper-{size}", "ready": has("mlx_whisper"),
                    "get": "pip install mlx-whisper  (downloads its model on first use, about 1.6 GB)"})
    if m["nvidia_gb"] >= 4:
        out.append({"engine": "faster", "model": "large-v3-turbo" if m["nvidia_gb"] >= 6 else "medium", "ready": has("faster_whisper"),
                    "get": "pip install faster-whisper  (downloads its model on first use, about 1.6 GB)"})
    size = "turbo" if ram >= 6 else "small"
    ready = has("sherpa_onnx") and any(sherpa_folder(size).glob("*tokens.txt"))
    out.append({"engine": "sherpa", "model": size, "ready": ready,
                "get": f"pip install sherpa-onnx, then engines.py --get whisper  (about {SHERPA[size]} MB)"})
    return out


# Each listener takes 16 kHz samples and a language, and returns (text, [(start, end, words)]).

def studio_listener():
    s = voice_studio.settings()
    if not s:
        return None
    st = voice_studio.Studio(s).connect()
    return st.transcribe


def sherpa_listener(folder):
    import sherpa_onnx
    pick = lambda part: str((sorted(Path(folder).glob(f"*{part}*.int8.onnx")) or sorted(Path(folder).glob(f"*{part}*.onnx")))[0])
    made = {}

    def hear(x, lang):
        if lang not in made:
            made[lang] = sherpa_onnx.OfflineRecognizer.from_whisper(
                encoder=pick("encoder"), decoder=pick("decoder"), tokens=str(next(Path(folder).glob("*tokens.txt"))),
                language=lang, task="transcribe", num_threads=min(4, os.cpu_count() or 1), enable_segment_timestamps=True)
        s = made[lang].create_stream()
        s.set_option("max_tokens_per_second", "25")
        s.set_option("max_context_tokens", "440")
        s.accept_waveform(16000, x)
        made[lang].decode_stream(s)
        r, size = s.result, len(x) / 16000
        begin, long, texts = (list(getattr(r, k, []) or []) for k in ("segment_timestamps", "segment_durations", "segment_texts"))
        timed = []
        for i, (t, d, words) in enumerate(zip(begin, long, texts)):
            stop = t + d if d > 0.3 else (begin[i + 1] if i + 1 < len(begin) and begin[i + 1] > t else size)
            timed.append((t, min(stop, size), words))
        return r.text, timed
    return hear


def mlx_listener(model):
    import mlx_whisper

    def hear(x, lang):
        r = mlx_whisper.transcribe(x, path_or_hf_repo=model, language=lang, word_timestamps=True, condition_on_previous_text=False)
        return r["text"], [(w["start"], w["end"], w["word"]) for s in r["segments"] for w in s.get("words", [])]
    return hear


def faster_listener(model):
    from faster_whisper import WhisperModel
    w = WhisperModel(model, device="cuda", compute_type="int8_float16")

    def hear(x, lang):
        segments, _ = w.transcribe(x, language=lang, word_timestamps=True, condition_on_previous_text=False)
        words = [(p.start, p.end, p.word) for s in segments for p in s.words or []]
        return "".join(p[2] for p in words), words
    return hear


def listeners(engine="auto", model=None):
    """Yield (name, listener) to try in order. Unusable ones are reported and skipped."""
    say = lambda t: print(t, file=sys.stderr)
    if engine in ("auto", "studio"):
        try:
            hear = studio_listener()
            if hear:
                yield "voice studio", hear
            elif engine == "studio":
                say("voice studio is not set up")
        except voice_studio.StudioError as e:
            say(f"voice studio not usable ({e}); using this machine instead")
    if model:
        yield f"sherpa ({Path(model).name})", sherpa_listener(model)
        return
    for o in options(machine()):
        if engine not in ("auto", "studio", o["engine"]) or not o["ready"]:
            continue
        try:
            hear = {"mlx": lambda: mlx_listener(o["model"]), "faster": lambda: faster_listener(o["model"]),
                    "sherpa": lambda: sherpa_listener(sherpa_folder(o["model"]))}[o["engine"]]()
            yield f"{o['engine']} ({o['model']})", hear
        except Exception as e:
            say(f"{o['engine']} would not start ({e}); trying the next one")


def fetch(url, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    part = target.with_suffix(target.suffix + ".part")
    with urllib.request.urlopen(url, timeout=60) as r, open(part, "wb") as f:
        shutil.copyfileobj(r, f, 1 << 20)
    part.replace(target)
    return target


def get(what):
    if what == "splitter":
        for name in (SPLITTER, CLEANER):
            if not (MODELS / name).exists():
                fetch(RELEASE + "source-separation-models/" + name, MODELS / name)
        return MODELS
    size = next(o["model"] for o in options(machine()) if o["engine"] == "sherpa")
    folder = sherpa_folder(size)
    if not any(folder.glob("*tokens.txt")):
        pack = fetch(RELEASE + f"asr-models/{folder.name}.tar.bz2", MODELS / f"{folder.name}.tar.bz2")
        with tarfile.open(pack) as t:
            t.extractall(MODELS, filter="data") if hasattr(tarfile, "data_filter") else t.extractall(MODELS)
        pack.unlink()
    return folder


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--get", choices=["whisper", "splitter"])
    a = ap.parse_args()
    if a.get:
        print("ready:", get(a.get))
        return 0
    m = machine()
    gpu = f"NVIDIA {m['nvidia_gb']:.0f} GB" if m["nvidia_gb"] else "Apple silicon" if m["apple_silicon"] else "no GPU used"
    print(f"machine: {m['system']}, {m['memory_gb']:.0f} GB memory, {gpu}")
    s = voice_studio.settings()
    if not s:
        print("voice studio: not set up (optional)")
    else:
        try:
            voice_studio.Studio(s).connect()
            print("voice studio: ready, used first")
        except voice_studio.StudioError as e:
            print(f"voice studio: not usable ({e})")
    for i, o in enumerate(options(m)):
        print(f"{'best fit' if i == 0 else 'also fits'}: {o['engine']} {o['model']}: " + ("ready" if o["ready"] else "needs " + o["get"]))
    split = [has("sherpa_onnx") and (MODELS / n).exists() for n in (SPLITTER, CLEANER)]
    state = "ready" if all(split) else "works, but --get splitter adds the 53 MB cleaner" if split[0] else \
        "needs pip install sherpa-onnx, then engines.py --get splitter  (120 MB)"
    print("vocal splitter: " + state
          + ("; demucs is installed too" if has("demucs") else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
