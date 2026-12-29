#!/usr/bin/env python3
"""Profile the voice and map when each part plays, from a folder of separated tracks.

    python analyze_stems.py separated/htdemucs/SONG [--json out.json]
    python analyze_stems.py vocals.wav               (voice profile only)

Expects vocals, drums, bass and other as wav, mp3 or flac, as Demucs writes them (see
references/stems.md). Needs numpy and ffmpeg. A clean solo recording also works, so the
same command profiles the user's own voice.
Separation leaks: quiet traces of one part turn up in another. The script does not name
instruments; use references/listening-checklist.md for that.
"""
import argparse
import json
import sys
from pathlib import Path

import analyze_audio as base

SR = 22050
HOP = 220
FPS = SR / HOP


def level_db(x, hop):
    n = len(x) // hop
    return 20 * np.log10(np.sqrt(np.mean(x[:n * hop].reshape(n, hop) ** 2, 1)) + 1e-6)


def activity(x, loudest):
    """Merge one-second blocks within 30 dB of the loudest part into (start, end) spans."""
    on = level_db(x, SR) > loudest - 30
    spans = []
    for i, flag in enumerate(on):
        if flag and spans and i - spans[-1][1] <= 2:
            spans[-1][1] = i + 1
        elif flag:
            spans.append([i, i + 1])
    return [s for s in spans if s[1] - s[0] >= 2], round(float(np.mean(on)), 2)


def pitch_track(x):
    size = 1024
    f = base.frames(x, size, HOP)
    lo, hi = int(SR / 1000), int(SR / 65)
    win = np.hanning(size)
    wac = np.fft.irfft(np.abs(np.fft.rfft(win, 2 * size)) ** 2)[:hi + 2]
    loud = np.sqrt(np.mean(f ** 2, 1))
    floor = np.percentile(loud, 95) * 0.06
    out = np.full(len(f), np.nan)
    for i in range(0, len(f), 2000):
        b = f[i:i + 2000]
        b = (b - b.mean(1, keepdims=True)) * win
        ac = np.fft.irfft(np.abs(np.fft.rfft(b, 2 * size, axis=1)) ** 2, axis=1)[:, :hi + 2]
        ac = ac / (ac[:, :1] + 1e-9) / (wac / wac[0])
        for j, r in enumerate(ac):
            seg = r[lo:hi]
            top = seg.max()
            if loud[i + j] < floor or top < 0.75:
                continue
            m = seg[1:-1]
            pk = np.where((m > 0.9 * top) & (m >= seg[:-2]) & (m >= seg[2:]))[0]
            if len(pk):
                k = pk[0] + 1
                a, c, d = seg[k - 1], seg[k], seg[k + 1]
                k = k + (a - d) / (2 * (a - 2 * c + d) - 1e-9)
                out[i + j] = 69 + 12 * np.log2(SR / (k + lo) / 440)
    return out, loud


def voiced_runs(p, jump=1.0, least=0.1):
    """Stretches of unbroken pitch, split where it jumps by more than a semitone."""
    runs, start = [], None
    for i in range(len(p) + 1):
        gone = i == len(p) or np.isnan(p[i])
        if start is not None and (gone or abs(p[i] - p[i - 1]) > jump):
            if (i - start) / FPS >= least:
                runs.append((start, i))
            start = None
        if start is None and not gone:
            start = i
    return runs


def steady_notes(smooth, least=0.6):
    """Stretches where the smoothed pitch stays within 0.7 semitone of where it began."""
    out, start = [], 0
    for i in range(1, len(smooth) + 1):
        if i == len(smooth) or abs(smooth[i] - np.mean(smooth[start:i])) > 0.7:
            if (i - start) / FPS >= least:
                out.append((start, i))
            start = i
    return out


def vibrato(y):
    """Rate in Hz, extent in cents each way, and how much of the movement it explains."""
    n = len(y)
    k = int(FPS * 0.3) | 1
    pad = np.pad(y, k // 2, mode="edge")
    d = y - np.convolve(pad, np.ones(k) / k, "valid")
    t = np.arange(n) / FPS
    best = (0, 0, 0)
    for hz in np.arange(3.5, 8.6, 0.1):
        amp = 2 * abs(np.sum(d * np.exp(-2j * np.pi * hz * t))) / n
        if amp > best[1]:
            best = (hz, amp, amp ** 2 / 2 / (np.var(d) + 1e-9))
    hz, amp, fit = best
    gain = 1 - np.sinc(hz * k / FPS)     # undo what the smoothing removed
    return hz, 100 * amp / max(gain, 0.3), fit


def voice_profile(x):
    p, loud = pitch_track(x)
    runs = voiced_runs(p)
    if not runs:
        return {"error": "no clear singing found in this track"}
    v = np.concatenate([p[a:b] for a, b in runs])
    q = [base.note_name(m) for m in np.percentile(v, [2, 25, 50, 75, 98])]
    held, slides, vib = [], 0, []
    for a, b in runs:
        y = p[a:b]
        k = min(int(FPS * 0.25) | 1, (b - a - 1) | 1)      # long enough to average out vibrato
        smooth = np.convolve(np.pad(y, k // 2, mode="edge"), np.ones(k) / k, "valid")[:b - a]
        slides += bool(np.ptp(smooth) > 1.5)
        for c, d in steady_notes(smooth):
            sec = (d - c) / FPS
            held.append((sec, (a + c) / FPS, base.note_name(np.median(y[c:d]))))
            hz, cents, fit = vibrato(y[c:d])
            if fit > 0.4 and cents > 12:
                vib.append((hz, cents))
    held.sort(reverse=True)
    # Phrases: loud stretches parted by gaps of 0.3 s or more.
    on = loud > np.percentile(loud, 95) * 0.06
    phrases, start, quiet = [], None, 0
    for i, flag in enumerate(np.append(on, [False] * int(FPS))):
        if flag:
            start, quiet = (i if start is None else start), 0
        elif start is not None:
            quiet += 1
            if quiet >= 0.3 * FPS:
                if (i - quiet - start) / FPS > 0.5:
                    phrases.append((start / FPS, (i - quiet) / FPS))
                start = None
    lengths = [b - a for a, b in phrases] or [0]
    gaps = [b[0] - a[1] for a, b in zip(phrases, phrases[1:]) if b[0] - a[1] < 4]
    spec = np.abs(np.fft.rfft(base.frames(x, 2048, 2048) * np.hanning(2048), axis=1)) ** 2
    fr = np.fft.rfftfreq(2048, 1 / SR)
    air = 10 * np.log10(spec[:, (fr > 4000) & (fr < 9000)].sum() / spec[:, (fr > 150) & (fr < 4000)].sum() + 1e-9)
    db = 20 * np.log10(loud[on] + 1e-6)
    share = round(len(vib) / len(held), 2) if held else 0
    return {
        "range": {"low": q[0], "comfortable_low": q[1], "middle": q[2], "comfortable_high": q[3], "high": q[4]},
        "held_notes": [f"{n} {s:.1f}s at {base.clock(t)}" for s, t, n in held[:5]],
        "vibrato": {"share_of_held_notes": share, "rate_hz": round(float(np.median([h for h, _ in vib])), 1),
                    "extent_cents": int(np.median([c for _, c in vib]))} if vib else "little or none on held notes",
        "notes_with_slides": round(slides / len(runs), 2),
        "phrases": {"count": len(phrases), "typical_seconds": round(float(np.median(lengths)), 1),
                    "longest_seconds": round(float(max(lengths)), 1),
                    "breath_gap_seconds": round(float(np.median(gaps)), 2) if gaps else None,
                    "starts": [base.clock(a) for a, _ in phrases[:12]]},
        "brightness": f"{air:.0f} dB above 4 kHz against the body ({'bright or breathy' if air > -16 else 'balanced' if air > -26 else 'dark'})",
        "loudness_spread_db": round(float(np.percentile(db, 90) - np.percentile(db, 10)), 1),
    }


def main():
    global np
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("path")
    ap.add_argument("--json")
    a = ap.parse_args()
    try:
        import numpy as np
    except ImportError:
        sys.exit("numpy is needed: pip install numpy")
    base.np = np
    path = Path(a.path)
    if path.is_dir():
        files = {f.stem.lower(): f for f in sorted(path.iterdir()) if f.suffix.lower() in (".wav", ".mp3", ".flac")}
        if "vocals" not in files:
            sys.exit(f"No vocals file in {path}. Found: {', '.join(files) or 'no audio'}")
    elif path.is_file():
        files = {"vocals": path}
    else:
        sys.exit(f"Not found: {path}")
    audio = {k: base.load(str(f), SR, 0, None) for k, f in files.items()}
    result = {"voice": voice_profile(audio["vocals"])}
    if len(audio) > 1:
        loudest = max(np.percentile(level_db(x, SR), 95) for x in audio.values())
        result["parts"] = {}
        for k, x in audio.items():
            spans, share = activity(x, loudest)
            result["parts"][k] = {
                "plays": [f"{base.clock(s)}-{base.clock(e)}" for s, e in spans],
                "share_of_song": share,
                "level_db_vs_loudest": round(float(np.percentile(level_db(x, SR), 75) - loudest), 1)}
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2)
    for part, values in result.items():
        print(part + ":")
        for k, v in values.items():
            print(f"  {k}: {v}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
