#!/usr/bin/env python3
"""Measure tempo, meter, notes, key and raga candidates, pitch range and energy of a recording.

    python analyze_audio.py FILE [--start S] [--end S] [--json out.json]
    python analyze_audio.py --notes "G#,C,C#,D#,G"      (key and raga candidates only)

Needs numpy, and ffmpeg on the PATH for reading files.
These are measurements of the full mix. The script cannot name instruments, and the
lead pitch may follow an instrument. For the voice, split the file and use analyze_stems.py.
"""
import argparse
import json
import shutil
import subprocess
import sys

NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
FLATS = {"DB": "C#", "EB": "D#", "GB": "F#", "AB": "G#", "BB": "A#", "CB": "B", "FB": "E", "E#": "F", "B#": "C"}
# Semitones above the tonic. Hints only: a raga is also its phrases and ornaments.
SCALES = {
    "major / Shankarabharanam / Bilawal": (0, 2, 4, 5, 7, 9, 11),
    "natural minor / Natabhairavi / Asavari": (0, 2, 3, 5, 7, 8, 10),
    "harmonic minor / Keeravani": (0, 2, 3, 5, 7, 8, 11),
    "Kalyani / Yaman / Lydian": (0, 2, 4, 6, 7, 9, 11),
    "Harikambhoji / Khamaj / Mixolydian": (0, 2, 4, 5, 7, 9, 10),
    "Kharaharapriya / Kafi / Dorian": (0, 2, 3, 5, 7, 9, 10),
    "Hanumatodi / Bhairavi / Phrygian": (0, 1, 3, 5, 7, 8, 10),
    "Mayamalavagowla / Bhairav": (0, 1, 4, 5, 7, 8, 11),
    "Charukesi": (0, 2, 4, 5, 7, 8, 10),
    "Mohanam / Bhoopali / major pentatonic": (0, 2, 4, 7, 9),
    "Hindolam / Malkauns": (0, 3, 5, 8, 10),
    "Madhyamavati": (0, 2, 5, 7, 10),
    "Shuddha Saveri / Durga": (0, 2, 5, 7, 9),
    "Shuddha Dhanyasi / minor pentatonic": (0, 3, 5, 7, 10),
    "Hamsadhwani": (0, 2, 4, 7, 11),
    "Gambhiranata": (0, 4, 5, 7, 11),
    "Hamsanadam": (0, 2, 6, 7, 11),
    "Amritavarshini": (0, 4, 6, 7, 11),
    "Revati": (0, 1, 5, 7, 10),
    "Shivaranjani": (0, 2, 3, 7, 9),
}


def scale_candidates(weights, top=6):
    """Rank scale and tonic pairs: used notes should be in the scale, and scale notes should be used."""
    total = sum(weights) or 1
    w = [x / total for x in weights]
    peak = max(w)
    rows = []
    for tonic in range(12):
        for name, degrees in SCALES.items():
            pcs = {(tonic + d) % 12 for d in degrees}
            inside = sum(w[p] for p in pcs)
            unused = sum(1 for p in pcs if w[p] < 0.12 * peak) / len(pcs)
            home = 0.10 * w[tonic] / peak + 0.05 * w[(tonic + 7) % 12] / peak
            rows.append((inside - 0.6 * unused + home, NAMES[tonic], name))
    rows.sort(reverse=True)
    return [{"tonic": t, "scale": s, "score": round(v, 2)} for v, t, s in rows[:top]]


def note_name(midi):
    m = int(round(midi))
    return f"{NAMES[m % 12]}{m // 12 - 1}"


def load(path, sr, start, end):
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg was not found on the PATH. Install it, or measure playback with browser_probe.js.")
    cmd = ["ffmpeg", "-v", "error", "-nostdin"]
    if start:
        cmd += ["-ss", str(start)]
    if end:
        cmd += ["-to", str(end)]
    cmd += ["-i", path, "-vn", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"]
    run = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    x = np.frombuffer(run.stdout, dtype=np.float32)
    if run.returncode or len(x) < sr * 5:
        sys.exit("Could not read at least 5 seconds of audio. " + run.stderr.decode(errors="replace")[-400:])
    return x


def frames(x, size, hop):
    n = 1 + (len(x) - size) // hop
    return np.lib.stride_tricks.sliding_window_view(x, size)[::hop][:n]


def onset_envelope(x, sr, accents=False):
    """Onset strength over time. `accents` keeps loud and soft beats further apart."""
    size, hop = 1024, 220
    fps = sr / hop
    win = np.hanning(size).astype(np.float32)
    f = frames(x, size, hop)
    flux, prev = [], None
    for i in range(0, len(f), 2000):
        mag = np.abs(np.fft.rfft(f[i:i + 2000] * win, axis=1))
        mag = np.sqrt(mag) if accents else np.log1p(100 * mag)
        if prev is not None:
            mag = np.vstack([prev, mag])
        flux.append(np.maximum(np.diff(mag, axis=0), 0).sum(1))
        prev = mag[-1:]
    env = np.concatenate(flux)
    k = int(fps)
    env = np.maximum(env - np.convolve(env, np.ones(k) / k, "same"), 0)
    # Widen each onset to about 50 ms, or beats that fall between frames score too low.
    return np.convolve(env, np.hanning(9) / np.hanning(9).sum(), "same"), fps


def autocorrelation(env):
    nfft = 2 ** int(np.ceil(np.log2(2 * len(env))))
    ac = np.fft.irfft(np.abs(np.fft.rfft(env, nfft)) ** 2)[:len(env)]
    return ac / (ac[0] + 1e-9)


def tempo(env, fps):
    ac = autocorrelation(env)
    bpms = np.arange(45, 200.1, 0.25)
    score = np.array([np.mean([np.interp(h * 60 / b * fps, np.arange(len(ac)), ac) for h in (1, 2, 3, 4)]) for b in bpms])
    order = [i for i in np.argsort(-score) if 0 < i < len(score) - 1 and score[i] >= max(score[i - 1], score[i + 1])]
    # The scores of half and double time are close, so prefer the one in the usual 70 to 140 range.
    best = order[0] if order else int(np.argmax(score))
    main = next((i for i in order[:5] if 70 <= bpms[i] <= 140 and score[i] > 0.8 * score[best]), best)
    others = [round(float(bpms[i]), 1) for i in order[:5] if i != main][:3]
    clear = "clear" if score[main] > 0.25 else "weak, possibly free rhythm"
    return {"bpm": round(float(bpms[main]), 1), "alternatives": others, "pulse": clear}


def pulse_grouping(env, fps):
    """Find the fastest steady pulse and whether it runs in groups of 3, 4, 5, 6, 7 or 8.

    A slow BPM often hides an odd groove: 57 "BPM" can be 57 groups of five fast pulses.
    """
    win = int(20 * fps)
    parts = [env[i:i + win] for i in range(0, max(1, len(env) - win // 2), win)]
    rates = np.arange(170, 430, 0.5)
    t = np.arange(win) / fps
    waves = np.exp(-2j * np.pi * rates[:, None] / 60 * t)
    power = sum(np.abs(waves[:, :len(q)] @ q) for q in parts) / (env.sum() + 1e-9)
    peaks = [i for i in range(1, len(rates) - 1) if power[i] >= max(power[i - 1], power[i + 1])]
    peaks = sorted(peaks, key=lambda i: -power[i])[:6]
    if not peaks or power[peaks[0]] < 0.12:
        return {"grouping": None, "note": "no steady fast pulse; may be free rhythm or a plain slow beat"}
    ac = autocorrelation(env)
    found = []
    for i in peaks:
        if power[i] < 0.6 * power[peaks[0]]:
            continue
        lag = 60 / rates[i] * fps
        at = np.array([np.interp(n * lag, np.arange(len(ac)), ac) for n in range(25)])
        for k in (3, 4, 5, 6, 7, 8):
            on = [n for n in range(1, 25) if n % k == 0]
            off = [n for n in range(1, 25) if n % k]
            # Fold each part onto one group to see which slots carry onsets. If the filled slots
            # share a divisor with k, the "group" is only a slower beat (or a smaller group).
            fold = np.zeros(k)
            for q in parts:
                n = int(len(q) / lag) // k * k
                if n < k:
                    continue
                grid = np.stack([np.interp(np.arange(n) * lag + d, np.arange(len(q)), q) for d in np.arange(0, lag, 1.0)])
                row = grid[np.argmax(grid.sum(1))].reshape(-1, k).mean(0)
                fold += np.roll(row, -int(np.argmax(row)))
            slots = [n for n in range(k) if fold[n] > 0.25 * fold.max()]
            contrast = float(np.mean(at[on]) - np.mean(at[off]))
            if np.gcd.reduce(slots + [k]) == 1:
                found.append((contrast, k, float(rates[i])))
    if not found:
        return {"grouping": None, "note": "a plain beat with little between the beats; count the bar by ear"}
    found.sort(reverse=True)
    score, k, rate = found[0]
    # 6 and 8 are 3 and 4 heard twice unless they are clearly stronger.
    for s, k2, rate2 in found:
        if k2 * 2 == k and abs(rate2 - rate) < 1 and s > 0.7 * score:
            score, k, rate = s, k2, rate2
    if score < 0.06:
        return {"grouping": None, "note": "steady pulse, but no clear grouping; count the bar by ear"}
    if k in (5, 7):
        setting = f"{k}/8 at {rate / 2:.0f} BPM (quarter note), or {rate / k:.0f} groups a minute"
    elif k in (3, 6):
        setting = f"6/8 or 3/4 family; main beat {rate / 3:.0f} BPM (dotted)"
    else:
        beat = rate / 2 if rate / 2 <= 145 else rate / 4
        setting = f"4/4 at {beat:.0f} BPM"
    rivals = sorted({k2 for s, k2, _ in found if s > 0.8 * score and k2 % k and k % k2})
    out = {"grouping": k, "fast_pulse_per_minute": round(rate, 1), "project_setting": setting,
           "strength": "clear" if score > 0.12 else "weak"}
    if rivals:
        out["also_possible"] = rivals
    if k in (5, 7):
        out["note"] = "odd meter: tell the music generator, and count it in the result"
    return out


def notes(x, sr):
    size, hop = 8192, 4096
    f = frames(x, size, hop)
    win = np.hanning(size).astype(np.float32)
    freqs = np.fft.rfftfreq(size, 1 / sr)
    midi = 69 + 12 * np.log2(np.maximum(freqs, 1) / 440)
    low = np.zeros(12)
    mel = np.zeros(12)
    dev = 0j
    masks = [(pc, np.where((np.round(midi).astype(int) % 12 == pc) & (midi > 32) & (midi < 48))[0],
              np.where((np.round(midi).astype(int) % 12 == pc) & (midi > 55) & (midi < 84))[0]) for pc in range(12)]
    region = np.where((midi > 55) & (midi < 84))[0]
    for i in range(0, len(f), 500):
        p = np.abs(np.fft.rfft(f[i:i + 500] * win, axis=1)) ** 2
        for band, lo_hi in ((low, 1), (mel, 2)):
            col = np.stack([p[:, m[lo_hi]].sum(1) for m in masks], 1)
            tot = col.sum(1, keepdims=True)
            good = tot[:, 0] > 1e-6 * size
            band += (col[good] / tot[good]).sum(0)
        for row in p:
            j = region[np.argmax(row[region])]
            if row[j] > 1e-4 * size and 0 < j < len(row) - 1:
                a, b, c = np.log(row[j - 1:j + 2] + 1e-12)
                shift = np.clip((a - c) / (2 * (a - 2 * b + c) - 1e-9), -0.5, 0.5)
                m = 69 + 12 * np.log2((j + shift) * sr / size / 440)
                if np.isfinite(m):
                    dev += np.exp(2j * np.pi * (m - round(m)))
    cents = int(round(100 * np.angle(dev) / (2 * np.pi)))
    return low, mel, cents


def lead_pitch(x, sr):
    """Autocorrelation pitch from 90 to 700 Hz after removing the bass."""
    size, hop = 1024, 220
    spec = np.fft.rfft(x)
    fr = np.fft.rfftfreq(len(x), 1 / sr)
    spec[fr < 140] = 0
    y = np.fft.irfft(spec, len(x)).astype(np.float32)
    f = frames(y, size, hop)
    lo, hi = int(sr / 700), int(sr / 90)
    win = np.hanning(size)
    wac = np.fft.irfft(np.abs(np.fft.rfft(win, 2 * size)) ** 2)[:hi + 2]
    out = []
    floor = 0.15 * np.sqrt(np.mean(y ** 2))
    for i in range(0, len(f), 2000):
        b = f[i:i + 2000] * win
        ac = np.fft.irfft(np.abs(np.fft.rfft(b, 2 * size, axis=1)) ** 2, axis=1)[:, :hi + 2]
        ac = ac / (ac[:, :1] + 1e-9) / (wac / wac[0])
        loud = np.sqrt(np.mean(f[i:i + 2000] ** 2, 1)) > floor
        for r, ok in zip(ac, loud):
            seg = r[lo:hi]
            top = seg.max()
            if not ok or top < 0.8:
                out.append(np.nan)
                continue
            inner = seg[1:-1]
            pk = np.where((inner > 0.92 * top) & (inner >= seg[:-2]) & (inner >= seg[2:]))[0]
            out.append(69 + 12 * np.log2(sr / (pk[0] + 1 + lo) / 440) if len(pk) else np.nan)
    p = np.array(out)
    v = p[~np.isnan(p)]
    if len(v) < 50:
        return None
    a, m, z = np.percentile(v, [5, 50, 95])
    return {"low": note_name(a), "middle": note_name(m), "high": note_name(z),
            "pitched_share": round(len(v) / len(p), 2)}


def sections(x, sr, start, step=30):
    """Notes and best scale per 30 seconds, to show drift or a change of home note."""
    out = []
    for i in range(0, len(x), step * sr):
        part = x[i:i + step * sr]
        if len(part) < 10 * sr:
            break
        mel = notes(part, sr)[1]
        top = [NAMES[j] for j in np.argsort(-mel) if mel[j] >= 0.15 * mel.max()][:7]
        best = scale_candidates(mel.tolist(), 1)[0]
        out.append((int(start + i / sr), top, f"{best['tonic']} {best['scale'].split(' / ')[0]}"))
    return out


def breaks(x, sr, start):
    """Half-second dips at least 9 dB under the typical level: breaths, stops and silences."""
    n = sr // 2
    db = np.array([20 * np.log10(np.sqrt(np.mean(x[i:i + n] ** 2)) + 1e-6) for i in range(0, len(x) - n, n)])
    typical = np.median(db)
    out, last = [], -9
    for i, d in enumerate(db):
        if d < typical - 9 and d == db[max(0, i - 2):i + 3].min() and i - last > 2:
            out.append((round(start + i / 2, 1), "near silence" if d < typical - 25 else "dip"))
            last = i
    return out


def stereo_width(path, start, end):
    """Side level against mid level. Under 0.05 is close to mono; None when the file is mono."""
    cmd = ["ffmpeg", "-v", "error", "-nostdin"] + (["-ss", str(start)] if start else []) + (["-to", str(end)] if end else [])
    probe = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-i", path], stderr=subprocess.PIPE).stderr.decode(errors="replace")
    if ", mono" in probe:
        return None
    raw = subprocess.run(cmd + ["-i", path, "-vn", "-ac", "2", "-ar", "11025", "-f", "f32le", "-"], stdout=subprocess.PIPE).stdout
    s = np.frombuffer(raw, dtype=np.float32).reshape(-1, 2)
    return round(float(np.sqrt(np.mean((s[:, 0] - s[:, 1]) ** 2) / (np.mean((s[:, 0] + s[:, 1]) ** 2) + 1e-12))), 2)


def energy(x, sr, start, step=10):
    out = []
    for i in range(0, len(x) - sr, step * sr):
        rms = np.sqrt(np.mean(x[i:i + step * sr] ** 2))
        out.append((int(start + i / sr), round(float(20 * np.log10(rms + 1e-6)), 1)))
    return out


def clock(s):
    return f"{int(s) // 60}:{int(s) % 60:02d}"


def main():
    global np
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file", nargs="?")
    ap.add_argument("--notes")
    ap.add_argument("--start", type=float, default=0)
    ap.add_argument("--end", type=float)
    ap.add_argument("--json")
    a = ap.parse_args()
    if a.notes:
        w = [0.0] * 12
        for n in a.notes.upper().replace("♯", "#").replace("♭", "B").split(","):
            n = FLATS.get(n.strip(), n.strip())
            if n not in NAMES:
                sys.exit(f"Unknown note: {n}")
            w[NAMES.index(n)] = 1.0
        for c in scale_candidates(w):
            print(f"{c['tonic']:3} {c['scale']}  ({c['score']})")
        return 0
    if not a.file:
        ap.error("give a FILE or --notes")
    try:
        import numpy as np
    except ImportError:
        sys.exit("numpy is needed: pip install numpy")
    sr = 22050
    x = load(a.file, sr, a.start, a.end)
    low, mel, cents = notes(x, sr)
    env, fps = onset_envelope(x, sr)
    share = mel / (mel.max() or 1)
    order = np.argsort(-share)
    result = {
        "seconds": round(len(x) / sr, 1),
        "tempo": tempo(env, fps),
        "pulse_grouping": pulse_grouping(onset_envelope(x, sr, accents=True)[0], fps),
        "tuning_cents_from_A440": cents,
        "melody_notes": {NAMES[i]: round(float(share[i]), 2) for i in order if share[i] >= 0.08},
        "low_notes": [NAMES[i] for i in np.argsort(-low)[:3]],
        "key_or_raga_candidates": scale_candidates(mel.tolist()),
        "lead_pitch_estimate": lead_pitch(x, sr),
        "stereo_width": stereo_width(a.file, a.start, a.end),
        "sections_30s": sections(x, sr, a.start),
        "breaks": breaks(x, sr, a.start),
        "energy_db": energy(x, sr, a.start),
    }
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2)
    for k, v in result.items():
        if k == "energy_db":
            hi = max(d for _, d in v)
            print("energy (each row is 10 s):")
            for t, d in v:
                print(f"  {clock(t):>5} {d:6.1f} dB {'#' * max(0, int(30 + d - hi))}")
        elif k == "sections_30s":
            print("notes and best scale by section:")
            for t, top, best in v:
                print(f"  {clock(t):>5} {' '.join(top):24} {best}")
        elif k == "breaks":
            print("breaks: " + (", ".join(f"{clock(t)} {kind}" for t, kind in v) or "none"))
        elif k == "key_or_raga_candidates":
            print("key or raga candidates (hints; close scores mean undecided):")
            for c in v:
                print(f"  {c['score']:5} {c['tonic']:3} {c['scale']}")
        else:
            print(f"{k}: {v}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
