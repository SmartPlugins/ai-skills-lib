#!/usr/bin/env python3
"""Give every sung word a time, for the read-along page made by build_reader.py.

From a recording (reverse analysis of the song):
    python make_timeline.py song.txt --audio song.mp3 --lang te [--voice song-vocals.mp3] -o timeline.json
From the beat alone (new lyrics or a song not recorded yet):
    python make_timeline.py song.txt --pulse 286 --group 5 [--line-pulses 20] -o timeline.json
On the timing of an analysed song, with new words of the same structure:
    python make_timeline.py new.txt --like timeline.json -o new_timeline.json

song.txt lists everything in the order it is sung, repeats included:
    [Refrain]                 a section heading
    the sung line
    ~ the same line in another script       (optional)
    = meaning of that line                  (optional)
    > meaning of the whole section          (optional)
    [Music: Interlude 2]      an instrumental stretch, 2 line-lengths long

--pulse and --group come from pulse_grouping in analyze_audio.py, which --audio runs by itself.
--audio listens with the voice studio when it is set up and answering, else with the best engine
installed on this machine (see engines.py). Needs numpy, and ffmpeg for --audio.
"""
import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

import lyric_meter


def parse(text):
    """Return a list of sections: {label, music, bars, lines, meaning}."""
    sections = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        music = re.fullmatch(r"\[(?:Music|♪)\s*:?\s*(.*?)\s*(\d+(?:\.\d+)?)?\]", line, re.I)
        head = re.fullmatch(r"\[(.+)\]", line)
        if music:
            sections.append({"label": music[1] or "Music", "music": True, "bars": float(music[2] or 1), "lines": [], "meaning": ""})
        elif head:
            sections.append({"label": head[1], "music": False, "lines": [], "meaning": ""})
        else:
            if not sections:
                sections.append({"label": "", "music": False, "lines": [], "meaning": ""})
            cur = sections[-1]
            if line[0] in "~=" and cur["lines"]:
                cur["lines"][-1]["alt" if line[0] == "~" else "meaning"] = line[1:].strip()
            elif line[0] == ">":
                cur["meaning"] = (cur["meaning"] + " " + line[1:].strip()).strip()
            else:
                cur["lines"].append({"text": line, "alt": "", "meaning": ""})
    return [s for s in sections if s["music"] or s["lines"]]


def word_units(line):
    """Length of each word: matras for Indian scripts, syllables otherwise."""
    out = []
    for w in line.split():
        if any(lyric_meter.indic(c) for c in w):
            out.append(max(1, lyric_meter.indic_line(w)[1]))
        else:
            out.append(max(1, lyric_meter.english_word(w)))
    # A conjunct at the start of a word can lengthen the one before; whole-line matras include that.
    return out, any(lyric_meter.indic(c) for c in line)


def line_pulses(line, group, default):
    units, indic = word_units(line)
    need = sum(units) if indic else 0
    if need <= default:
        return default
    return int(-(-need // group) * group)


def place_words(line, start, length, pulse):
    """Spread words over a line. Indian scripts take one pulse a matra when they fit."""
    units, indic = word_units(line["text"])
    total = sum(units)
    step = pulse if indic and pulse and total * pulse <= length * 1.02 and total * pulse > 0.6 * length else 0.94 * length / total
    t, out = start, []
    for word, u in zip(line["text"].split(), units):
        out.append([round(t, 2), round(t + u * step, 2), word])
        t += u * step
    return out


def lay_out(sections, starts, pulse, lengths, duration):
    """Turn section starts into rows, and mark every gap of three seconds or more as music."""
    rows, clock = [], 0.0
    # A stretch named in song.txt labels the gap at its own place; other gaps are named by where they fall.
    before = {i + 1: s["label"] for i, s in enumerate(sections) if s["music"]}
    k = 0
    for si, s in enumerate(sections):
        if s["music"]:
            continue
        for li, line in enumerate(s["lines"]):
            a, n = starts[k], lengths[k]
            k += 1
            if a - clock >= (0.5 if li == 0 and si in before else 3):   # always show a stretch the song file names
                rows.append({"kind": "music", "label": (before.get(si) if li == 0 else None) or ("Intro" if not rows else "Music"),
                             "start": round(clock, 2), "end": round(a, 2)})
            rows.append({"kind": "line", "section": si, "start": round(a, 2), "end": round(a + n, 2),
                         "words": place_words(line, a, n, pulse), **{x: line[x] for x in ("text", "alt", "meaning")}})
            clock = a + n
    if duration and duration - clock >= (0.5 if len(sections) in before else 3):
        rows.append({"kind": "music", "label": before.get(len(sections)) or "Outro", "start": round(clock, 2), "end": round(duration, 2)})
    return rows


def from_beat(sections, pulse, group, default):
    t, starts, lengths = 0.0, [], []
    for s in sections:
        if s["music"]:
            t += s["bars"] * default * pulse
        for line in s["lines"]:
            n = line_pulses(line["text"], group, default) * pulse
            starts.append(t)
            lengths.append(n)
            t += n
    return starts, lengths, t


# ---------- reverse analysis of a recording ----------

def simplify(text):
    """Letters only, with long and short vowels and aspirates merged, since singing blurs them."""
    out = []
    for ch in unicodedata.normalize("NFC", text.lower()):
        hit = lyric_meter.indic(ch)
        if hit:
            o = hit[1]
            o = {0x06: 0x05, 0x08: 0x07, 0x0A: 0x09, 0x0F: 0x0E, 0x13: 0x12, 0x40: 0x3F, 0x42: 0x41, 0x47: 0x46, 0x4B: 0x4A,
                 0x16: 0x15, 0x18: 0x17, 0x1B: 0x1A, 0x1D: 0x1C, 0x20: 0x1F, 0x22: 0x21, 0x25: 0x24, 0x27: 0x26, 0x2B: 0x2A,
                 0x2D: 0x2C, 0x33: 0x32, 0x31: 0x30, 0x23: 0x28, 0x36: 0x38, 0x37: 0x38}.get(o, o)
            if o not in (0x4D, 0x01, 0x3C, 0x3E):
                out.append(chr(0xE000 + o))
        elif ch.isalpha():
            out.append(ch)
    return "".join(out)


def trim_loop(text):
    """Cut the tail where the model got stuck repeating a syllable, keeping the words before it."""
    m = re.search(r"(\S{1,12}?\s?)\1{5,}", text)
    if m:
        text = text[:m.start()].strip()
    # A whole phrase said over and over: keep the first. Real refrains rarely repeat three times in 12 seconds.
    m = re.search(r"(\S.{9,90}?)\s*(?:\1\s*){2,}", text)
    return (text[:m.start()] + m[1]).strip() if m else text


def is_babble(text):
    """Whisper repeats itself when nobody is singing."""
    s = simplify(text)
    if len(s) < 6:
        return True
    pairs = {s[i:i + 2] for i in range(len(s) - 1)}
    return len(pairs) / (len(s) - 1) < 0.2


def spread_letters(text, timed, a, b):
    """Give each heard letter a time from the engine's own word or segment times when it has them."""
    parts = [(simplify(words.replace("\ufffd", "")), t, min(e, b - a)) for t, e, words in timed]
    parts = [p for p in parts if p[0] and p[2] > p[1]]
    if sum(len(q) for q, _, _ in parts) < 0.8 * len(simplify(text)):
        parts = [(simplify(text), 0.0, b - a)]
    return [(a + t + (e - t) * (i + 0.5) / len(q), c) for q, t, e in parts for i, c in enumerate(q)]


def sung_map(x, step=1600):
    """For a separated voice: which tenths of a second carry singing."""
    import numpy as np
    n = len(x) // step
    db = 20 * np.log10(np.sqrt(np.mean(x[:n * step].reshape(n, step) ** 2, 1)) + 1e-6)
    on = db > np.percentile(db, 90) - 24
    quiet, out = 0, on.copy()                          # ignore gaps shorter than 0.4 s: those are consonants
    for i, v in enumerate(np.append(on, True)):
        if v:
            if 0 < quiet < 4:
                out[i - quiet:i] = True
            quiet = 0
        else:
            quiet += 1
    return out


def on_sung_time(letters, sung):
    """Move letters that landed in a silence onto the singing around it, keeping their order."""
    import numpy as np
    out, where = [], np.flatnonzero(sung) / 10
    for t, c in letters:
        i = np.searchsorted(where, t)
        near = where[max(0, i - 1):i + 1]
        out.append((float(near[np.argmin(np.abs(near - t))]) if len(near) else t, c))
    return out


def listen(audio, lang, engine="auto", model=None, voice=None, size=12.0):
    """Transcribe in windows. The separated voice, when given, only marks where nobody sings:
    listening to the full mix proved steadier than listening to the voice alone."""
    import numpy as np
    import analyze_audio
    import engines
    analyze_audio.np = np
    x = analyze_audio.load(audio, 16000, 0, None)
    total = len(x) / 16000
    sung = sung_map(analyze_audio.load(voice, 16000, 0, None)) if voice else None
    for name, hear in engines.listeners(engine, model):
        print(f"  listening with {name}", file=sys.stderr)
        letters, rough, empty, a = [], [], [], 0.0
        try:
            while a < total - 1:
                b = min(total, a + size)
                part = x[int(a * 16000):int(b * 16000)]
                text, timed = hear(part, lang) if np.sqrt(np.mean(part ** 2)) > 1e-3 else ("", [])
                text = trim_loop(text.replace("\ufffd", "").strip())
                timed = [(s, e, trim_loop(w)) for s, e, w in timed]
                if is_babble(text):
                    empty.append((round(a, 1), round(b, 1)))
                else:
                    rough.append({"start": round(a, 1), "end": round(b, 1), "text": text})
                    letters += spread_letters(text, timed, a, b)
                print(f"  listened to {b:.0f} of {total:.0f} s", file=sys.stderr)
                a = b
            if sung is not None:
                letters = on_sung_time(letters, sung)
            return letters, rough, empty, total, name, sung
        except Exception as e:                         # a studio that drops out, a model that runs out of memory
            print(f"  {name} stopped ({e}); trying the next choice", file=sys.stderr)
    return None


def align(lines, letters):
    """Match known lyrics to what was heard, in order. Returns matches as (line, share of line, time)."""
    import numpy as np
    known = [(i, (j + 0.5) / len(q), c) for i, q in enumerate(map(simplify, lines)) for j, c in enumerate(q)]
    n, m = len(known), len(letters)
    score = np.zeros((n + 1, m + 1), np.float32)
    score[1:, 0] = -0.6 * np.arange(1, n + 1)
    back = np.zeros((n + 1, m + 1), np.int8)
    for i in range(1, n + 1):
        c = known[i - 1][2]
        for j in range(1, m + 1):
            d = score[i - 1, j - 1] + (2 if letters[j - 1][1] == c else -1)
            u, l = score[i - 1, j] - 0.6, score[i, j - 1] - 0.6
            best = max(d, u, l)
            score[i, j] = best
            back[i, j] = 0 if best == d else 1 if best == u else 2
    i, j, hits = n, int(np.argmax(score[n])), []
    while i and j:
        if back[i, j] == 0:
            if known[i - 1][2] == letters[j - 1][1]:
                hits.append((known[i - 1][0], known[i - 1][1], letters[j - 1][0]))
            i, j = i - 1, j - 1
        elif back[i, j] == 1:
            i -= 1
        else:
            j -= 1
    return hits[::-1]


def fit_lines(sections, hits, lengths, total, empty, sung):
    """Place every line at once, weighing what was heard against the steady beat.

    Lines like to follow each other directly. A pause is allowed but costs something, so one
    misheard line can't pull its neighbours about, while a real interlude still opens up.
    """
    import numpy as np
    lines = [l["text"] for s in sections for l in s["lines"]]
    grid = np.arange(0, total, 0.1)
    n = len(grid)
    bare = np.zeros(n, "f4")                           # time with no words in it
    for a, b in empty:
        bare[int(a * 10):int(b * 10)] = 1
    if sung is not None:
        bare[:min(n, len(sung))] = np.maximum(bare[:min(n, len(sung))], ~sung[:n])
    cum = np.concatenate([[0], np.cumsum(bare)])
    gap = grid[:, None] - grid[None, :]                # start of this line minus start of the one before
    heard, cost, back = [], None, []
    for i, text in enumerate(lines):
        mine = [t - share * lengths[i] for line, share, t in hits if line == i]
        sure = min(1.0, len(mine) / max(4.0, 0.6 * len(simplify(text))))
        at = float(np.median(mine)) if len(mine) >= 3 else None
        heard.append(at)
        here = np.zeros(n, "f4")
        if at is not None:
            here += sure * np.minimum(np.abs(grid - at), 3.0)
        end = np.minimum(n, np.arange(n) + int(lengths[i] * 10))
        here += 2.5 * (cum[end] - cum[np.arange(n)]) / (lengths[i] * 10)
        here[grid + 0.6 * lengths[i] > total] = 99
        if cost is None:
            cost = here
            continue
        off = gap - lengths[i - 1]
        step = np.where(np.abs(off) < 0.16, 0, np.where(off > 0, 1.6 + 0.02 * off, 1.2 + 2.5 * np.abs(off)))
        step[off < -0.25 * lengths[i - 1]] = 99
        both = cost[None, :] + step
        back.append(np.argmin(both, 1))
        cost = both.min(1) + here
    j = int(np.argmin(cost))
    path = [j]
    for row in reversed(back):
        j = int(row[j])
        path.append(j)
    starts = [float(grid[j]) for j in reversed(path)]
    for i in range(len(starts) - 1):                   # a line that starts early shortens the one before
        lengths[i] = min(lengths[i], max(0.5, starts[i + 1] - starts[i]))
    trust, k = [], 0
    for s in sections:
        if s["music"]:
            continue
        m = len(s["lines"])
        off = [abs(heard[i] - starts[i]) for i in range(k, k + m) if heard[i] is not None]
        trust.append({"section": s["label"], "lines_matched": f"{sum(o < 1.5 for o in off)} of {m}",
                      "typical_miss_seconds": round(float(np.median(off)), 1) if off else None})
        k += m
    return starts, trust


def close_gaps(starts, lengths, empty, sung):
    """A gap with no silence and no wordless stretch in it is a held line, not music."""
    for i in range(len(starts) - 1):
        a, b = starts[i] + lengths[i], starts[i + 1]
        if b - a < 3:
            continue
        wordless = sum(max(0, min(b, e) - max(a, s)) for s, e in empty)
        quiet = sum(not sung[k] for k in range(int(a * 10), min(int(b * 10), len(sung)))) / 10 if sung is not None else 0
        if max(wordless, quiet) < 1.5:
            lengths[i] = b - starts[i]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("song")
    ap.add_argument("-o", "--out", default="timeline.json")
    ap.add_argument("--audio")
    ap.add_argument("--voice", help="the voice alone, from split_song.py, to mark exactly where nobody sings")
    ap.add_argument("--engine", choices=["auto", "studio", "mlx", "faster", "sherpa"], default="auto")
    ap.add_argument("--model", help="an unpacked sherpa-onnx Whisper folder, if not using the default place")
    ap.add_argument("--lang", default="en", help="te, hi, sa, kn, ml, en ...")
    ap.add_argument("--pulse", type=float, help="fast pulses a minute")
    ap.add_argument("--group", type=int, default=4)
    ap.add_argument("--line-pulses", type=int, help="pulses in one sung line (default 4 groups)")
    ap.add_argument("--like", help="timeline.json of a song to borrow the timing from")
    a = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sections = parse(Path(a.song).read_text(encoding="utf-8-sig"))
    lines = [l["text"] for s in sections for l in s["lines"]]
    if not lines:
        sys.exit("No lyric lines found in " + a.song)
    info = {}
    if a.like:
        old = json.loads(Path(a.like).read_text(encoding="utf-8"))
        slots = [r for r in old["rows"] if r["kind"] == "line"]
        if len(slots) < len(lines):
            sys.exit(f"The new song has {len(lines)} lines but the timing has {len(slots)}. Match the structure, or use --pulse.")
        if len(slots) > len(lines):
            print(f"note: {len(slots) - len(lines)} timed line(s) at the end are left over", file=sys.stderr)
        starts, lengths = [r["start"] for r in slots[:len(lines)]], [r["end"] - r["start"] for r in slots[:len(lines)]]
        a.pulse, a.group, total = old.get("pulse_per_minute"), old.get("group"), old["duration"]
        pulse = 60 / a.pulse if a.pulse else 0
        info["timing"] = "borrowed from the analysed song"
    else:
        if a.audio and not a.pulse:
            import numpy as np
            import analyze_audio
            analyze_audio.np = np
            y = analyze_audio.load(a.audio, 22050, 0, None)
            env, fps = analyze_audio.onset_envelope(y, 22050)
            g = analyze_audio.pulse_grouping(analyze_audio.onset_envelope(y, 22050, accents=True)[0], fps)
            if g["grouping"]:
                a.pulse, a.group = g["fast_pulse_per_minute"], g["grouping"]
            else:                                      # plain beat: count four pulses to a beat
                a.pulse, a.group = 4 * analyze_audio.tempo(env, fps)["bpm"], 4
        if not a.pulse:
            sys.exit("Give --audio, --like, or --pulse with --group.")
        pulse = 60 / a.pulse
        default = a.line_pulses or 4 * a.group
        starts, lengths, total = from_beat(sections, pulse, a.group, default)
        info["timing"] = "worked out from the beat"
        if a.audio:
            heard = listen(a.audio, a.lang, a.engine, a.model, a.voice)
            if not heard:
                sys.exit("Nothing here can listen to the song. Run engines.py to see what fits this machine, "
                         "or leave out --audio, give --pulse, and use Set timing in the page.")
            letters, rough, empty, total, who, sung = heard
            hits = align(lines, letters)
            starts, trust = fit_lines(sections, hits, lengths, total, empty, sung)
            info = {"timing": "matched to the recording", "listened_with": who, "matched": trust, "no_words_heard": empty}
            Path(a.out).with_suffix(".draft.json").write_text(json.dumps(rough, ensure_ascii=False, indent=1), encoding="utf-8")
    if a.audio and not a.like:
        close_gaps(starts, lengths, empty, sung)
    rows = lay_out(sections, starts, pulse, lengths, total)
    out = {"duration": round(total, 2), "pulse_per_minute": a.pulse, "group": a.group, **info,
           "sections": [{"label": s["label"], "meaning": s["meaning"]} for s in sections], "rows": rows}
    Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{info['timing']}; {len(lines)} lines over {total:.0f} s")
    for r in rows:
        name = "♪ " + r["label"] if r["kind"] == "music" else sections[r["section"]]["label"]
        print(f"  {int(r['start']) // 60}:{r['start'] % 60:04.1f}  {name}")
    for t in info.get("matched", []):
        print(f"  match: {t['section']}: {t['lines_matched']} lines heard where placed, typical miss {t['typical_miss_seconds']} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
