#!/usr/bin/env python3
"""Take the voice out of a song, or the music out from behind a voice.

    python split_song.py SONG_OR_VIDEO                      karaoke track and voice track
    python split_song.py SONG --keep karaoke --guide 15     karaoke with the voice left in at 15%
    python split_song.py SONG --keep vocals                 the voice alone
    python split_song.py SONG --strength strong             if a faint voice can still be heard
    python split_song.py VIDEO --video                      also the video with the karaoke track on it
    python split_song.py VIDEO --keep soundtrack            only pull the sound out of a video

Works on any file ffmpeg reads. The default uses two small splitters (120 MB, no graphics card);
--engine demucs uses Demucs when it is installed. Results go beside the source, or in --out.
Originals are never changed.
"""
import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import engines

RATE = 44100


def ffmpeg(*args, data=None, read=False):
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg was not found on the PATH.")
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", *([] if data is not None else ["-nostdin"]), *map(str, args)],
                       input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if r.returncode:
        sys.exit("ffmpeg could not do that: " + r.stderr.decode(errors="replace")[-300:])
    return r.stdout if read else None


def load(path):
    raw = ffmpeg("-i", path, "-vn", "-ac", 2, "-ar", RATE, "-f", "f32le", "-", read=True)
    x = np.frombuffer(raw, "<f4").reshape(-1, 2).T
    if x.shape[1] < RATE:
        sys.exit("There is less than a second of sound in that file.")
    return x


def save(path, x):
    quality = ["-b:a", "192k"] if path.suffix in (".mp3", ".m4a") else []
    ffmpeg("-f", "f32le", "-ar", RATE, "-ac", 2, "-i", "pipe:0", *quality, path, data=np.clip(x, -1, 1).T.astype("<f4").tobytes())


def run_model(name, x, label):
    """Run one splitter. Long songs go through in overlapping pieces, joined with a crossfade."""
    import sherpa_onnx as s
    m = s.OfflineSourceSeparationModelConfig(num_threads=min(4, engines.machine()["cores"]))
    m.uvr = s.OfflineSourceSeparationUvrModelConfig(model=str(engines.MODELS / name))
    tool = s.OfflineSourceSeparation(s.OfflineSourceSeparationConfig(model=m))
    size, lap = 60 * RATE, 2 * RATE
    found, weight = np.zeros_like(x), np.zeros(x.shape[1], "f4")
    a, total = 0, x.shape[1]
    while True:
        b = min(total, a + size)
        if total - b < 5 * RATE:
            b = total
        part = np.ascontiguousarray(x[:, a:b])
        got = np.asarray(tool.process(sample_rate=RATE, samples=part).stems[0].data)[:, :b - a]
        ramp = np.ones(got.shape[1], "f4")
        if a:
            ramp[:lap] = np.linspace(0, 1, lap)
        if b < total:
            ramp[-lap:] = np.linspace(1, 0, lap)
        found[:, a:a + got.shape[1]] += got * ramp
        weight[a:a + got.shape[1]] += ramp
        print(f"  {label}: {b / RATE:.0f} of {total / RATE:.0f} s", file=sys.stderr)
        if b == total:
            return found / np.maximum(weight, 1e-6)
        a = b - lap


SIZE, STEP = 4096, 1024


def spectra(x):
    """Yield (start, spectrum) blocks for one channel, so long songs stay small in memory."""
    win = np.hanning(SIZE + 1)[:-1].astype("f4")
    pad = np.pad(x, (SIZE, 2 * SIZE))
    count = (len(pad) - SIZE) // STEP + 1
    for i in range(0, count, 512):
        rows = np.stack([pad[j * STEP:j * STEP + SIZE] for j in range(i, min(count, i + 512))])
        yield i, np.fft.rfft(rows * win, axis=1)


def quietest(first, second, voice, strong):
    """Join two karaoke tracks by keeping, at each moment and pitch, whichever is quieter.

    Each splitter leaves a different trace of the voice, so what one leaves the other has usually
    removed. Music is in both, so it stays. `strong` also turns down spots the voice had filled.
    """
    out = np.zeros_like(first)
    win = np.hanning(SIZE + 1)[:-1].astype("f4")
    for ch in range(first.shape[0]):
        n = first.shape[1]
        total, norm = np.zeros(n + 4 * SIZE, "f4"), np.zeros(n + 4 * SIZE, "f4")
        for (i, p), (_, q), (_, v) in zip(spectra(first[ch]), spectra(second[ch]), spectra(voice[ch])):
            keep = np.where(np.abs(p) <= np.abs(q), p, q)
            if strong:
                a, b = np.abs(keep) ** 2, np.abs(v) ** 2
                near = lambda z: (np.vstack([z[:1], z[:-1]]) + z + np.vstack([z[1:], z[-1:]])) / 3
                a, b = near(a), near(b)
                keep = keep * np.maximum(np.sqrt(a / (a + 0.05 * b + 1e-12)), 0.2)
            rows = np.fft.irfft(keep, SIZE, axis=1).astype("f4") * win
            for j, row in enumerate(rows, i):
                total[j * STEP:j * STEP + SIZE] += row
                norm[j * STEP:j * STEP + SIZE] += win ** 2
        out[ch] = (total / np.maximum(norm, 1e-3))[SIZE:SIZE + n]
    return out


def light(x, strength):
    """Return (voice, music)."""
    if not engines.has("sherpa_onnx"):
        sys.exit("The splitter needs: pip install sherpa-onnx")
    if not (engines.MODELS / engines.SPLITTER).exists():
        sys.exit("The splitter is not here yet. After asking the user: python engines.py --get splitter  (120 MB)")
    voice = run_model(engines.SPLITTER, x, "finding the voice")
    music = x - voice
    if strength == "light":
        return voice, music
    if not (engines.MODELS / engines.CLEANER).exists():
        print("note: only one splitter is here, so a faint voice may remain. engines.py --get splitter adds the second (53 MB).")
        return voice, music
    return voice, quietest(music, run_model(engines.CLEANER, x, "cleaning the music"), voice, strength == "strong")


def demucs(path, x):
    if not engines.has("demucs"):
        sys.exit("Demucs is not installed. See references/stems.md, or leave out --engine demucs.")
    with tempfile.TemporaryDirectory() as t:
        src = Path(t) / "song.wav"
        save(src, x)
        r = subprocess.run([sys.executable, "-m", "demucs", "--two-stems=vocals", "-o", t, str(src)])
        found = list(Path(t).rglob("vocals.wav"))
        if r.returncode or not found:
            sys.exit("Demucs did not finish. The light splitter is still available.")
        v = load(found[0])
    n = min(v.shape[1], x.shape[1])
    return np.pad(v[:, :n], ((0, 0), (0, x.shape[1] - n)))


def main():
    global np
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("media")
    ap.add_argument("--keep", choices=["both", "karaoke", "vocals", "soundtrack"], default="both")
    ap.add_argument("--guide", type=float, default=0, metavar="PERCENT", help="how much voice to leave in the karaoke track")
    ap.add_argument("--video", action="store_true", help="put the karaoke track back on the video")
    ap.add_argument("--strength", choices=["light", "clean", "strong"], default="clean",
                    help="light: one pass, may leave a faint voice; clean: two splitters; strong: also dips the music where the voice was")
    ap.add_argument("--engine", choices=["light", "demucs"], default="light")
    ap.add_argument("--format", choices=["mp3", "wav", "flac"], default="mp3")
    ap.add_argument("--out")
    a = ap.parse_args()
    if not 0 <= a.guide <= 100:
        ap.error("--guide is a percentage from 0 to 100")
    try:
        import numpy as np
    except ImportError:
        sys.exit("numpy is needed: pip install numpy")
    src = Path(a.media)
    if not src.is_file():
        sys.exit(f"Not found: {src}")
    out = Path(a.out) if a.out else src.parent
    out.mkdir(parents=True, exist_ok=True)
    name = lambda kind, ext=a.format: out / f"{src.stem}-{kind}.{ext}"
    x = load(src)
    made = []
    if a.keep == "soundtrack":
        save(name("soundtrack"), x)
        made.append(name("soundtrack"))
    else:
        if a.engine == "demucs":
            voice = demucs(src, x)
            music = x - voice
        else:
            voice, music = light(x, a.strength if a.keep != "vocals" else "light")
        level = lambda y: 20 * np.log10(np.sqrt(np.mean(y ** 2)) + 1e-9)
        if a.keep in ("both", "vocals"):
            save(name("vocals"), voice)
            made.append(name("vocals"))
        if a.keep in ("both", "karaoke") or a.video:
            backing = music + voice * (a.guide / 100)
            save(name("karaoke"), backing)
            made.append(name("karaoke"))
            if a.video:
                ffmpeg("-i", src, "-i", name("karaoke"), "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                       "-shortest", name("karaoke-video", "mp4"))
                made.append(name("karaoke-video", "mp4"))
        if level(voice) < level(x) - 25:
            print("note: very little voice was found. Is this already an instrumental?")
    for p in made:
        print("made", p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
