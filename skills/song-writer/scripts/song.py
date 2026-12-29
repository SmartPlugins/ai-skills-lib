#!/usr/bin/env python3
"""Check a written song, then turn it into something playable.

    python song.py check song.txt               do words, notes, bars, scale and range agree?
    python song.py build song.txt -o outdir     guide track, backing track, MIDI, lead sheet, lyrics
    python song.py build song.txt -o outdir --key E        same song, moved to suit a singer
    python song.py scales [name]                scales and ragas it knows

The song file is described in references/song-file.md. Checking, MIDI and the lead sheet need only
Python 3.9 or newer. The audio tracks need numpy; MP3 needs ffmpeg too, otherwise they are WAV.
The guide plays the tune on a plain tone. It does not sing.
"""
import argparse
import json
import re
import shutil
import struct
import subprocess
import sys
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lyric_meter import english_word, indic, word_aksharas  # noqa: E402

NAMES = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]
LETTER = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
SARGAM = {"S": 0, "R1": 1, "R2": 2, "R3": 3, "G1": 2, "G2": 3, "G3": 4, "M1": 5, "M2": 6, "P": 7,
          "D1": 8, "D2": 9, "D3": 10, "N1": 9, "N2": 10, "N3": 11}
USUAL = ("S", "R1", "R2", "G2", "G3", "M1", "M2", "P", "D1", "D2", "N2", "N3")     # one everyday name per semitone
SCALES = {
    "major": (0, 2, 4, 5, 7, 9, 11), "minor": (0, 2, 3, 5, 7, 8, 10), "harmonic minor": (0, 2, 3, 5, 7, 8, 11),
    "dorian": (0, 2, 3, 5, 7, 9, 10), "mixolydian": (0, 2, 4, 5, 7, 9, 10), "phrygian": (0, 1, 3, 5, 7, 8, 10),
    "lydian": (0, 2, 4, 6, 7, 9, 11), "major pentatonic": (0, 2, 4, 7, 9), "minor pentatonic": (0, 3, 5, 7, 10),
    "blues": (0, 3, 5, 6, 7, 10), "chromatic": tuple(range(12)),
    # ragas: the notes only. Phrases, order and ornament are what make the raga; see references/melody.md
    "mohanam": (0, 2, 4, 7, 9), "hindolam": (0, 3, 5, 8, 10), "hamsadhwani": (0, 2, 4, 7, 11),
    "shankarabharanam": (0, 2, 4, 5, 7, 9, 11), "kalyani": (0, 2, 4, 6, 7, 9, 11),
    "mayamalavagowla": (0, 1, 4, 5, 7, 8, 11), "kharaharapriya": (0, 2, 3, 5, 7, 9, 10),
    "natabhairavi": (0, 2, 3, 5, 7, 8, 10), "hanumatodi": (0, 1, 3, 5, 7, 8, 10),
    "harikambhoji": (0, 2, 4, 5, 7, 9, 10), "keeravani": (0, 2, 3, 5, 7, 8, 11), "charukesi": (0, 2, 4, 5, 7, 8, 10),
    "madhyamavati": (0, 2, 5, 7, 10), "suddha saveri": (0, 2, 5, 7, 9), "suddha dhanyasi": (0, 3, 5, 7, 10),
    "abhogi": (0, 2, 3, 5, 9), "revati": (0, 1, 5, 7, 10), "sivaranjani": (0, 2, 3, 7, 9),
    "chakravakam": (0, 1, 4, 5, 7, 9, 10), "simhendramadhyamam": (0, 2, 3, 6, 7, 8, 11),
}
ALIASES = {"bhoopali": "mohanam", "bhupali": "mohanam", "malkauns": "hindolam", "bilaval": "shankarabharanam",
           "yaman": "kalyani", "bhairav": "mayamalavagowla", "kafi": "kharaharapriya", "asavari": "natabhairavi",
           "hindustani bhairavi": "hanumatodi", "khamaj": "harikambhoji", "kirwani": "keeravani",
           "madhumad sarang": "madhyamavati", "durga": "suddha saveri", "dhani": "suddha dhanyasi",
           "bairagi": "revati", "bairagi bhairav": "revati", "shivaranjani": "sivaranjani", "ahir bhairav": "chakravakam",
           "natural minor": "minor", "aeolian": "minor", "ionian": "major"}
CHORDS = {"": (0, 4, 7), "m": (0, 3, 7), "min": (0, 3, 7), "7": (0, 4, 7, 10), "maj7": (0, 4, 7, 11), "m7": (0, 3, 7, 10),
          "dim": (0, 3, 6), "aug": (0, 4, 8), "sus2": (0, 2, 7), "sus4": (0, 5, 7), "5": (0, 7), "6": (0, 4, 7, 9),
          "m6": (0, 3, 7, 9), "add9": (0, 4, 7, 14), "9": (0, 4, 7, 10, 14), "m7b5": (0, 3, 6, 10)}
EPS = 1e-6


class SongError(Exception):
    pass


def pitch_class(text):
    m = re.fullmatch(r"([A-G])(#|b)?", text)
    if not m:
        raise SongError(f"'{text}' is not a note name such as D, F# or Bb")
    return (LETTER[m[1]] + {"#": 1, "b": -1, None: 0}[m[2]]) % 12


def note_name(midi):
    return f"{NAMES[midi % 12]}{midi // 12 - 1}"


def letter_note(text):
    m = re.fullmatch(r"([A-G])(#|b)?(-?\d)", text)
    if not m:
        raise SongError(f"'{text}' is not a note such as D4, F#4 or Bb3")
    return 12 * (int(m[3]) + 1) + LETTER[m[1]] + {"#": 1, "b": -1, None: 0}[m[2]]


def number(text):
    try:
        if "/" in text:
            a, b = text.split("/")
            v = float(a) / float(b)
        else:
            v = float(text)
    except (ValueError, ZeroDivisionError):
        raise SongError(f"'{text}' is not a length in beats")
    if not 0 < v <= 256:
        raise SongError(f"a length of {text} beats is out of range")
    return v


def scale_notes(text):
    name = re.sub(r"^raga[m]?\s+", "", text.strip().lower())
    name = ALIASES.get(name, name)
    if name in SCALES:
        return SCALES[name]
    parts = text.split()
    if len(parts) >= 3 and all(p in SARGAM for p in parts):
        return tuple(sorted({SARGAM[p] for p in parts}))
    raise SongError(f"scale '{text}' is not known. Give its notes instead, such as: scale: S R2 G3 P D2")


def syllables(words):
    """Return [(text, long or None, starts a word?)]. '-' splits a word, '--' is a real hyphen."""
    out, warn = [], []
    for word in words.split():
        if not re.search(r"\w", word):
            if out:                                     # a dash or danda standing alone
                out[-1][0] += " " + word
            continue
        parts = [p.replace("\0", "-") for p in word.replace("--", "\0").split("-") if p]
        if any(indic(c) for c in word):
            bits = []
            for p in parts:
                a = word_aksharas(p)
                lead = re.match(r"[^\w]*", p)[0]
                for u in a:
                    bits.append([u[0], u[1], u[2]])
                if bits:
                    tail = re.search(r"[^\w\u0900-\u0D7F]*$", p)[0]
                    bits[-1][0] += tail
                    bits[-len(a)][0] = lead + bits[-len(a)][0] if a else bits[-1][0]
            for i, b in enumerate(bits):
                heavy = b[1] or (i + 1 < len(bits) and bits[i + 1][2])
                out.append([b[0], heavy, i == 0])
        else:
            if len(parts) == 1 and english_word(word) > 1 and word.isascii():
                warn.append(word.strip(".,;:!?\"'()"))
            out += [[p, None, i == 0] for i, p in enumerate(parts)]
    return out, warn


def plain(words):
    return re.sub(r"\s+", " ", " ".join(w.replace("--", "\0").replace("-", "").replace("\0", "-") for w in words.split()))


class Song:
    def __init__(self, text, key=None):
        self.head = {"title": "Untitled", "key": "C", "scale": "major", "tempo": "90", "meter": "4/4", "notation": "letters",
                     "count-in": "1", "drone": "", "groove": "", "feel": "", "style": "", "language": "", "range": ""}
        self.sections, self.problems, self.notices = [], [], []
        self.read(text)
        try:
            self.setup(key)
        except (ValueError, IndexError):
            raise SongError("The tempo, meter, range or count-in at the top can't be read. See references/song-file.md")
        self.lay_out()

    def read(self, text):
        section, seen = None, {}
        for no, raw in enumerate(text.splitlines(), 1):
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            m = re.fullmatch(r"\[(.+)\]", line)
            if m:
                section = {"name": m[1].strip(), "units": [], "line": no}
                self.sections.append(section)
                continue
            if ":" not in line:
                raise SongError(f"line {no}: expected 'something: value', got '{line[:40]}'")
            k, v = (s.strip() for s in line.split(":", 1))
            k = k.lower()
            if section is None:
                if k not in self.head:
                    raise SongError(f"line {no}: '{k}' is not a heading I know ({', '.join(self.head)})")
                self.head[k] = v
            elif k in ("words", "music"):
                section["units"].append({"kind": k, "words": v if k == "words" else "", "label": v, "no": no, "notes": "", "chords": ""})
            elif k in ("notes", "chords", "say", "meaning"):
                if not section["units"]:
                    raise SongError(f"line {no}: put 'words:' or 'music:' before '{k}:'")
                u = section["units"][-1]
                u[k] = (u.get(k, "") + " " + v).strip()
            else:
                raise SongError(f"line {no}: '{k}' is not one of words, notes, chords, music, say, meaning")
        for s in self.sections:                         # an empty section repeats the one with its name
            name = s["name"].lower()
            if s["units"]:
                seen.setdefault(name, s)
            elif name in seen:
                s["units"], s["repeat"] = seen[name]["units"], True
            else:
                raise SongError(f"line {s['line']}: [{s['name']}] is empty and there is no earlier one to repeat")
        if not self.sections:
            raise SongError("There are no sections. Start one with [Verse 1].")

    def setup(self, key):
        h = self.head
        self.sargam = h["notation"].lower().startswith("sargam")
        self.tonic = pitch_class(h["key"])
        self.shift = 0
        if key:
            self.shift = (pitch_class(key) - self.tonic + 6) % 12 - 6
        self.scale = scale_notes(h["scale"])
        self.tempo = float(h["tempo"])
        top, bottom = (int(x) for x in h["meter"].split("/"))
        if not (20 <= self.tempo <= 400 and 1 <= top <= 16 and bottom in (2, 4, 8, 16)):
            raise ValueError
        self.bar, self.bottom = top, bottom
        self.beat = 60 / self.tempo                      # one beat is one bottom-number note
        self.count_in = int(h["count-in"]) * self.bar
        if not 0 <= self.count_in <= 64:
            raise ValueError
        # Sa sits between F3 and E4 unless told otherwise, e.g. "key: D" with "range: A3-D5"
        self.range = tuple(letter_note(x) for x in re.split(r"\s*(?:-|to)\s*", h["range"])) if h["range"] else None
        if self.range and len(self.range) != 2:
            raise ValueError
        base = 48 + self.tonic
        self.sa = base + 12 if self.tonic <= 4 else base
        self.degree = {}
        for v, name in enumerate(USUAL):                 # a bare letter means the one form in the scale
            if v in self.scale and len(name) == 2:
                self.degree.setdefault(name[0], []).append(v)

    def pitch(self, text):
        if not self.sargam:
            return letter_note(text)
        m = re.fullmatch(r"([SRGMPDN][123]?)('{0,2}|,{0,2})", text)
        if not m:
            raise SongError(f"'{text}' is not sargam such as S, R2, G3, P, or N3,")
        name = m[1]
        if name in SARGAM:
            v = SARGAM[name]
        else:
            forms = sorted(set(self.degree.get(name, [])))
            if len(forms) != 1:
                raise SongError(f"'{name}' alone is unclear in this scale; write {name}1, {name}2 or {name}3")
            v = forms[0]
        return self.sa + v + 12 * m[2].count("'") - 12 * m[2].count(",")

    def sargam_name(self, midi):
        v, octave = (midi - self.sa) % 12, (midi - self.sa) // 12
        name = USUAL[v]
        return name + ("'" * octave if octave > 0 else "," * -octave)

    def notes(self, text, where):
        out, at = [], 0.0
        for tok in text.split():
            if tok == "|":
                if abs(at / self.bar - round(at / self.bar)) > EPS:
                    self.problems.append(f"{where}: a bar line falls after {at:g} beats, but bars are {self.bar}")
                continue
            name, _, length = tok.partition(":")
            held = name.startswith("~")
            length = number(length) if length else 1.0
            rest = name in ("_", "~_")
            out.append({"at": at, "len": length, "pitch": None if rest else self.pitch(name.lstrip("~")), "held": held})
            at += length
        return out, at

    def chords(self, text, total, where):
        text = text.strip()
        if not text:
            return []
        out, at = [], 0.0
        bars = [b.split() for b in text.strip("| ").split("|")]
        for bar in bars:
            timed = [c for c in bar if ":" in c]
            for c in bar:
                name, _, length = c.partition(":")
                length = number(length) if length else self.bar / len(bar) if not timed else 1.0
                if name not in ("-", "NC"):
                    m = re.fullmatch(r"([A-G][#b]?)([a-z0-9]*)(?:/([A-G][#b]?))?", name)
                    if not m or m[2] not in CHORDS:
                        raise SongError(f"{where}: chord '{name}' is not known. Qualities: {', '.join(q or 'major' for q in CHORDS)}")
                    out.append({"at": at, "len": length, "name": name, "root": pitch_class(m[1]), "tones": CHORDS[m[2]],
                                "bass": pitch_class(m[3] or m[1]), "quality": m[2], "slash": bool(m[3])})
                at += length
        if total and abs(at - total) > EPS:
            self.problems.append(f"{where}: chords last {at:g} beats but the notes last {total:g}")
        return out

    def lay_out(self):
        self.events, self.chord_events, self.lines = [], [], []
        at, done = float(self.count_in), {}
        for s in self.sections:
            s["start"] = at
            for i, u in enumerate(s["units"], 1):
                where = f"[{s['name']}] line {i} (file line {u['no']})"
                quiet = s.get("repeat")
                before = len(self.problems)
                try:
                    notes, total = self.notes(u["notes"], where)
                    chords = self.chords(u["chords"], total, where)
                except SongError as e:
                    msg = str(e)
                    raise SongError(msg if msg.startswith("[") else f"{where}: {msg}")
                if not total:
                    total = sum(c["len"] for c in chords)
                if not total:
                    m = re.fullmatch(r"(\d+)\s*bars?", u["label"].strip())
                    total = float(m[1]) * self.bar if m else 0.0
                if not total:
                    self.problems.append(f"{where}: has no notes, chords or length")
                    continue
                if abs(total / self.bar - round(total / self.bar)) > EPS:
                    self.problems.append(f"{where}: lasts {total:g} beats, which is not a whole number of {self.bar}-beat bars")
                sung, sylls = [], []
                if u["kind"] == "words":
                    sylls, unsplit = syllables(u["words"])
                    starts = [n for n in notes if n["pitch"] is not None and not n["held"]]
                    if notes and len(starts) != len(sylls):
                        hint = f" Split with hyphens: {', '.join(unsplit[:4])}." if unsplit else ""
                        self.problems.append(f"{where}: {len(sylls)} syllables but {len(starts)} notes that start one.{hint} "
                                             f"Syllables: {' '.join(x[0] for x in sylls)}")
                    if notes and notes[0]["held"]:
                        self.problems.append(f"{where}: the first note can't be a held one (~)")
                k = -1
                for n in notes:
                    if n["pitch"] is None:
                        continue
                    if not n["held"]:
                        k += 1
                    ev = {"at": at + n["at"], "len": n["len"], "pitch": n["pitch"] + self.shift, "held": n["held"],
                          "text": sylls[k][0] if 0 <= k < len(sylls) and not n["held"] else "",
                          "word": sylls[k][2] if 0 <= k < len(sylls) else True, "syl": k, "sung": u["kind"] == "words"}
                    self.events.append(ev)
                    sung.append(ev)
                for c in chords:
                    self.chord_events.append({**c, "at": at + c["at"], "root": (c["root"] + self.shift) % 12, "bass": (c["bass"] + self.shift) % 12})
                if quiet:
                    del self.problems[before:]
                line = {"section": s, "unit": u, "start": at, "len": total, "notes": sung, "sylls": sylls, "raw": notes, "chords": chords, "where": where}
                self.lines.append(line)
                at += total
            s["end"] = at
        self.total = at

    def seconds(self, beats):
        return beats * self.beat

    def review(self):
        """Things a singer would trip on. Not errors."""
        out = self.notices
        voice = [e for e in self.events if e["sung"]]
        fresh = [l for l in self.lines if not l["section"].get("repeat")]
        allowed = {(self.tonic + self.shift + v) % 12 for v in self.scale}
        if voice:
            lo, hi = min(e["pitch"] for e in voice), max(e["pitch"] for e in voice)
            out.append(f"Tune runs {note_name(lo)} to {note_name(hi)}, {hi - lo} semitones.")
            if hi - lo > 19:
                out.append("CHECK: that is wider than an octave and a half, hard for most singers.")
            if self.range:
                a, b = self.range
                if lo < a or hi > b:
                    fits = [s for s in range(-11, 12) if lo + s >= a and hi + s <= b]
                    move = min(fits, key=abs) if fits else None
                    fix = f"--key {NAMES[(self.tonic + self.shift + move) % 12]}" if move is not None and abs(move) <= 6 else None
                    out.append(f"CHECK: outside the singer's range {note_name(a)} to {note_name(b)}. "
                               + (f"Build with {fix} ({move:+d} semitones)." if fix else "Rewrite the extremes, or change the octave."))
        for l in fresh:
            n = l["notes"]
            if l["unit"]["kind"] != "words" or not n:
                continue
            odd = sorted({note_name(e["pitch"]) for e in n if e["pitch"] % 12 not in allowed})
            if odd:
                out.append(f"CHECK: {l['where']}: {', '.join(odd)} not in the scale. Fine if meant as colour.")
            for x, y in zip(n, n[1:]):
                if abs(x["pitch"] - y["pitch"]) > 12:
                    out.append(f"CHECK: {l['where']}: jump of {abs(x['pitch'] - y['pitch'])} semitones, {note_name(x['pitch'])} to {note_name(y['pitch'])}.")
            starts = [e for e in n if not e["held"]]
            for i in range(len(starts) - 3):
                span = self.seconds(starts[i + 3]["at"] - starts[i]["at"])
                if span and 3 / span > 7:
                    out.append(f"CHECK: {l['where']}: more than 7 syllables a second around '{starts[i]['text']}'. Hard to sing clearly.")
                    break
            held = {}
            for e in n:
                held[e["syl"]] = held.get(e["syl"], 0) + e["len"]
            pairs = [(l["sylls"][k], v) for k, v in held.items() if 0 <= k < len(l["sylls"])]
            for (a, x), (b, y) in zip(pairs, pairs[1:]):
                if a[1] is True and b[1] is False and x * 2 <= y:
                    out.append(f"CHECK: {l['where']}: long '{a[0]}' gets half or less of the time of short '{b[0]}'. It may sound like another word.")
                    break
        run = 0.0                                       # time since the singer could last breathe
        last = None
        for e in voice:
            if last is None or e["at"] - (last["at"] + last["len"]) > 0.15 / self.beat:
                run = e["at"]
            if self.seconds(e["at"] + e["len"] - run) > 9:
                name = next(l["where"] for l in self.lines if l["start"] <= e["at"] < l["start"] + l["len"])
                out.append(f"CHECK: more than 9 seconds with no rest, by {name}. Add a rest (_) to breathe.")
                run = float("inf")
            last = e
        groups = {}
        for s in self.sections:
            if not s.get("repeat"):
                groups.setdefault(re.sub(r"[\s\d]+$", "", s["name"].lower()), []).append(s)
        for same in groups.values():
            for s in same[1:]:
                a = [len(l["sylls"]) for l in self.lines if l["section"] is same[0] and l["sylls"]]
                b = [len(l["sylls"]) for l in self.lines if l["section"] is s and l["sylls"]]
                if len(a) != len(b):
                    out.append(f"CHECK: [{same[0]['name']}] has {len(a)} lines and [{s['name']}] has {len(b)}.")
                elif any(abs(x - y) > 2 for x, y in zip(a, b)):
                    out.append(f"CHECK: line lengths differ: [{same[0]['name']}] {a}, [{s['name']}] {b}.")
        peaks = {}
        for l in self.lines:
            if l["notes"] and l["unit"]["kind"] == "words":
                n = l["section"]["name"]
                peaks[n] = max(peaks.get(n, 0), max(e["pitch"] for e in l["notes"]))
        if len(peaks) > 1:
            out.append("Highest note by section: " + ", ".join(f"{k} {note_name(v)}" for k, v in peaks.items()) + ".")
        return out

    # ---- files ----

    def midi(self):
        ppq = 480
        t = lambda beats: round(beats * ppq * 4 / self.bottom)

        def var(n):
            b = [n & 127]
            while n > 127:
                n >>= 7
                b.append(n & 127 | 128)
            return bytes(reversed(b))

        def track(items):
            data, now = b"", 0
            for when, _, msg in sorted(items, key=lambda x: (x[0], x[1])):
                data += var(when - now) + msg
                now = when
            data += var(max(0, t(self.total) - now)) + b"\xff\x2f\x00"
            return b"MTrk" + struct.pack(">I", len(data)) + data

        meta = lambda kind, b: b"\xff" + bytes([kind]) + var(len(b)) + b
        quarter = round(60_000_000 / (self.tempo * 4 / self.bottom))
        quarter = min(quarter, 0xFFFFFF)
        lead = [(0, 0, meta(3, self.head["title"].encode())), (0, 0, meta(0x51, struct.pack(">I", quarter)[1:])),
                (0, 0, meta(0x58, bytes([self.bar, {2: 1, 4: 2, 8: 3, 16: 4}[self.bottom], 24, 8])))]
        lead += [(t(s["start"]), 0, meta(6, s["name"].encode())) for s in self.sections]
        tune = [(0, 0, meta(3, b"Tune")), (0, 0, b"\xc0\x49")]      # flute
        for e in self.events:
            a, b = t(e["at"]), t(e["at"] + e["len"])
            if e["text"]:
                tune.append((a, 1, meta(5, ((" " if e["word"] else "") + e["text"]).encode())))
            tune += [(a, 2, bytes([0x90, e["pitch"], 92])), (max(a + 1, b - 10), 0, bytes([0x80, e["pitch"], 0]))]
        back = [(0, 0, meta(3, b"Chords")), (0, 0, b"\xc1\x00")]
        for c in self.chord_events:
            a, b = t(c["at"]), t(c["at"] + c["len"])
            for p in [36 + c["bass"]] + [voiced(c["root"] + x) for x in c["tones"]]:
                back += [(a, 2, bytes([0x91, p, 64])), (max(a + 1, b - 10), 0, bytes([0x81, p, 0]))]
        beats = [(0, 0, meta(3, b"Beat"))]
        for at, kind in self.pulse():
            beats += [(t(at), 2, bytes([0x99, {"count": 37, "low": 36, "high": 42, "mid": 38}[kind], 80])),
                      (t(at) + 60, 0, bytes([0x89, {"count": 37, "low": 36, "high": 42, "mid": 38}[kind], 0]))]
        tracks = [track(x) for x in (lead, tune, back, beats)]
        return b"MThd" + struct.pack(">IHHH", 6, 1, len(tracks), ppq) + b"".join(tracks)

    def groups(self):
        g = self.head["groove"].replace(" ", "")
        if re.fullmatch(r"\d+(\+\d+)+", g):
            parts = [int(x) for x in g.split("+")]
            if sum(parts) != self.bar:
                raise SongError(f"groove {g} adds up to {sum(parts)}, but the bar has {self.bar} beats")
            return parts
        return {5: [2, 3], 6: [3, 3], 7: [3, 2, 2], 8: [4, 4], 9: [3, 3, 3], 10: [2, 3, 2, 3], 12: [3, 3, 3, 3],
                4: [2, 2]}.get(self.bar, [self.bar])

    def pulse(self):
        out = [(float(i), "count") for i in range(self.count_in)]
        if self.head["groove"].lower() == "none":
            return out
        starts, at = [], 0
        for g in self.groups():
            starts.append(at)
            at += g
        for b in range(int(self.count_in), int(round(self.total))):
            i = (b - self.count_in) % self.bar
            out.append((float(b), "low" if i == 0 else "mid" if i in starts else "high"))
        return out

    def lead_sheet(self):
        h = self.head
        key = NAMES[(self.tonic + self.shift) % 12]
        out = [f"# {h['title']}", "", f"Key {key}, {h['scale']}. {self.bar}/{self.bottom} at {self.tempo:g} beats a minute. "
               f"{clock(self.seconds(self.total))} with the count-in.", ""]
        if self.sargam:
            out += [f"S = {note_name(self.sa + self.shift)}. A comma is the octave below, an apostrophe the octave above.", ""]
        for s in self.sections:
            out += [f"## {s['name']}  ({clock(self.seconds(s['start']))})", ""]
            if s.get("repeat"):
                out += ["*As before.*", ""]
                continue
            for l in (x for x in self.lines if x["section"] is s):
                u = l["unit"]
                block = []
                names = [(c["at"], self.moved(c)) for c in l["chords"]]
                if names:
                    block.append("chords  " + "  ".join(f"{n}({beat_text(c['len'])})" for (_, n), c in zip(names, l["chords"])))
                if l["raw"]:
                    cells, k = [], -1
                    for n in l["raw"]:
                        if n["pitch"] is None:
                            cells.append(["", "rest", beat_text(n["len"])])
                            continue
                        k += not n["held"]
                        p = n["pitch"]
                        name = self.sargam_name(p) if self.sargam else note_name(p + self.shift)
                        w = l["sylls"][k][0] if not n["held"] and 0 <= k < len(l["sylls"]) else "~" if n["held"] else ""
                        cells.append([w, name, beat_text(n["len"])])
                    if l["sylls"]:
                        out += [f"**{plain(u['words'])}**", ""]
                        out += [x for extra in (u.get("say"), u.get("meaning")) if extra for x in (f"*{extra}*", "")]
                    if block:
                        out += [block[0], ""]
                    out += ["| " + " | ".join(c[i] or " " for c in cells) + " |" + ("\n|" + "---|" * len(cells) if i == 0 else "") for i in range(3)]
                    out.append("")
                else:
                    out += [f"**{plain(u['words']) or 'Music'}**", ""] + block + [""]
        return "\n".join(out)

    def moved(self, c):
        name = NAMES[(c["root"] + self.shift) % 12] if self.shift else re.match(r"[A-G][#b]?", c["name"])[0]
        bass = "/" + (NAMES[(c["bass"] + self.shift) % 12] if self.shift else c["name"].split("/")[1]) if c["slash"] else ""
        return name + c["quality"] + bass

    def lyrics(self):
        out = []
        for s in self.sections:
            out.append(f"[{s['name']}]")
            out += [plain(u["words"]) for u in s["units"] if u["kind"] == "words"]
            out.append("")
        return "\n".join(out)

    def timeline(self):
        """The format stem-and-frame's build_reader.py takes."""
        rows, secs = [], []
        for s in self.sections:
            secs.append({"label": s["name"], "meaning": ""})
        idx = {id(s): i for i, s in enumerate(self.sections)}
        r2 = lambda b: round(self.seconds(b), 2)
        if self.count_in:
            rows.append({"kind": "music", "section": 0, "label": "Count-in", "start": 0, "end": r2(self.count_in)})
        for l in self.lines:
            base = {"section": idx[id(l["section"])], "start": r2(l["start"]), "end": r2(l["start"] + l["len"])}
            if not l["sylls"] or not l["notes"]:
                rows.append({"kind": "music", "label": l["section"]["name"], **base})
                continue
            words = []
            for e in l["notes"]:
                if e["held"] or not e["text"]:
                    if words:
                        words[-1][1] = r2(e["at"] + e["len"])
                elif e["word"] or not words:
                    words.append([r2(e["at"]), r2(e["at"] + e["len"]), e["text"]])
                else:
                    words[-1][1] = r2(e["at"] + e["len"])
                    words[-1][2] += e["text"]
            rows.append({"kind": "line", "text": plain(l["unit"]["words"]), "words": words,
                         "alt": l["unit"].get("say", ""), "meaning": l["unit"].get("meaning", ""), **base})
        return {"duration": r2(self.total), "sections": secs, "rows": rows}


    def generator(self):
        """Settings for a music generator that has separate fields; comfy.py reads it."""
        h = self.head
        third = "minor" if 3 in self.scale and 4 not in self.scale else "major"
        lang = {"telugu": "te", "hindi": "hi", "sanskrit": "sa", "english": "en", "tamil": "ta"}.get(h["language"].lower(), h["language"].lower())
        out = {"lyrics": self.lyrics().strip(), "language": lang or "en", "keyscale": f"{NAMES[(self.tonic + self.shift) % 12]} {third}",
               "bpm": round(self.tempo * 4 / self.bottom), "seconds": round(self.seconds(self.total - self.count_in))}
        if str(self.bar) in ("2", "3", "4", "6"):
            out["timesignature"] = str(self.bar)
        if h["style"]:
            out["style"] = h["style"]
        return out


def beat_text(v):
    return f"{v:g}" if abs(v * 4 - round(v * 4)) < EPS else f"{round(v * 3)}/3" if abs(v * 3 - round(v * 3)) < 1e-3 else f"{v:.2f}"


def voiced(p):
    """Keep chords around middle C, under the voice."""
    return 53 + (p - 53) % 12


def clock(s):
    s = round(s)
    return f"{s // 60}:{s % 60:02d}"


def render(song, guide):
    import numpy as np
    rate = 44100
    size = int((song.seconds(song.total) + 2.5) * rate)
    mix = np.zeros(size, "f4")
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)

    def add(at, sig, gain):
        i = int(song.seconds(at) * rate)
        n = min(len(sig), size - i)
        if n > 0:
            mix[i:i + n] += (sig[:n] * gain).astype("f4")

    def tone(freq, secs, parts, attack, release, fall=0.0):
        n = int((secs + release) * rate)
        x = np.arange(n) / rate
        s = sum(a * np.sin(2 * np.pi * freq * k * x) for k, a in parts if freq * k < rate / 2.2)
        env = np.minimum(1, x / attack) * np.exp(-fall * x)
        env *= np.clip((secs + release - x) / release, 0, 1)
        return s * env

    if guide:                                            # joined notes slide a little, as a voice does
        runs = []
        for e in song.events:
            if e["held"] and runs and abs(runs[-1][-1]["at"] + runs[-1][-1]["len"] - e["at"]) < EPS:
                runs[-1].append(e)
            else:
                runs.append([e])
        for run in runs:
            secs = [song.seconds(e["len"]) for e in run]
            n = int(sum(secs) * rate)
            if n < 64:
                continue
            x = np.arange(n) / rate
            f = np.concatenate([np.full(int(s * rate) + 1, hz(e["pitch"])) for e, s in zip(run, secs)])
            f = np.resize(f, n) if len(f) < n else f[:n]
            w = max(1, int(0.05 * rate))
            f = np.convolve(np.pad(f, (w // 2, w - 1 - w // 2), "edge"), np.ones(w) / w, "valid")[:n]
            f = f * (1 + 0.004 * np.sin(2 * np.pi * 5.2 * x) * np.clip((x - 0.25) / 0.3, 0, 1))
            ph = 2 * np.pi * np.cumsum(f) / rate
            s = np.sin(ph) + 0.45 * np.sin(2 * ph) + 0.22 * np.sin(3 * ph) + 0.08 * np.sin(4 * ph)
            env = np.minimum(1, x / 0.025) * np.clip((x[-1] - x) / 0.05, 0, 1)
            add(run[0]["at"], s * env, 0.26)
    for c in song.chord_events:
        secs = song.seconds(c["len"])
        for p in c["tones"]:
            add(c["at"], tone(hz(voiced(c["root"] + p)), secs, [(1, 1), (2, .4), (3, .15)], .02, .25, .6), 0.075)
        add(c["at"], tone(hz(36 + c["bass"]), secs, [(1, 1), (2, .5), (3, .2)], .01, .15, .8), 0.16)
    drone = song.head["drone"].split()
    if not drone and not song.chord_events:
        drone = ["S", "P"] if 7 in song.scale else ["S", "M1"] if 5 in song.scale else ["S"]
    if drone and drone != ["none"]:
        for d in drone:
            if d not in SARGAM:
                raise SongError(f"drone '{d}' should be sargam names such as: drone: S P")
        base = 36 + (song.tonic + song.shift) % 12
        pitches = [base + 12 + (SARGAM[d] if d != "S" else 0) for d in drone] + [base + 12, base]
        at, i, step = float(song.count_in), 0, max(0.55, song.beat) / song.beat
        while at < song.total:
            add(at, tone(hz(pitches[i % len(pitches)]), 2.4, [(k, .8 / k) for k in range(1, 9)], .03, .6, 1.0), 0.05)
            at += step
            i += 1
    rng = np.random.default_rng(1)
    noise = rng.standard_normal(rate // 5)
    x = np.arange(rate // 5) / rate
    hits = {"count": np.sin(2 * np.pi * 1500 * x) * np.exp(-60 * x) * .22,
            "low": np.sin(2 * np.pi * (55 * x + 6 * (1 - np.exp(-30 * x)) / 3)) * np.exp(-16 * x) * .42,
            "mid": (np.sin(2 * np.pi * 190 * x) * .6 + noise * .15) * np.exp(-28 * x) * .2,
            "high": np.diff(noise, prepend=0) * np.exp(-90 * x) * .05}
    for at, kind in song.pulse():
        add(at, hits[kind], 1)
    peak = float(np.max(np.abs(mix))) or 1
    fade = int(0.8 * rate)
    mix[-fade:] *= np.linspace(1, 0, fade)
    return (np.tanh(mix * min(1.2, 0.9 / peak)) * 32000).astype("<i2"), rate


def save_audio(data, rate, path):
    wav = path.with_suffix(".wav")
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(data.tobytes())
    if shutil.which("ffmpeg"):
        mp3 = path.with_suffix(".mp3")
        r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-b:a", "192k", str(mp3)], capture_output=True)
        if r.returncode == 0:
            wav.unlink()
            return mp3
    return wav


def main():
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("check", "build"):
        p = sub.add_parser(name)
        p.add_argument("song")
        p.add_argument("--key", help="move the whole song to this key, the nearest way")
        if name == "build":
            p.add_argument("-o", "--out", default="song-out")
            p.add_argument("--no-audio", action="store_true")
    sub.add_parser("scales").add_argument("name", nargs="*")
    a = ap.parse_args()
    try:
        if a.cmd == "scales":
            wanted = " ".join(a.name).lower()
            for n, v in SCALES.items():
                other = [k for k, x in ALIASES.items() if x == n]
                if not wanted or wanted in n or any(wanted in o for o in other):
                    deg = " ".join(USUAL[i] for i in v)
                    print(f"{n}{' (' + ', '.join(other) + ')' if other else ''}: {deg}")
            return 0
        path = Path(a.song)
        song = Song(path.read_text(encoding="utf-8-sig"), a.key)
        song.groups()
        print(f"{song.head['title']}: {clock(song.seconds(song.total))} including the count-in, {len(song.sections)} sections, "
              f"{sum(bool(l['sylls']) for l in song.lines)} sung lines.")
        for p in song.problems:
            print("FIX:", p)
        for n in song.review():
            print(n)
        if song.problems:
            print(f"{len(song.problems)} thing(s) to fix before building.")
            return 1
        if a.cmd == "check":
            print("Words, notes and bars agree.")
            return 0
        out = Path(a.out)
        out.mkdir(parents=True, exist_ok=True)
        stem = re.sub(r"[^\w -]+", "", song.head["title"]).strip().replace(" ", "-") or "song"
        made = []
        fields = song.generator()
        for name, body in ((f"{stem}-lead-sheet.md", song.lead_sheet()), (f"{stem}-lyrics.txt", song.lyrics()),
                           (f"{stem}-generator.json", json.dumps(fields, ensure_ascii=False, indent=2)),
                           (f"{stem}-timeline.json", json.dumps(song.timeline(), ensure_ascii=False))):
            (out / name).write_text(body, encoding="utf-8")
            made.append(name)
        (out / f"{stem}.mid").write_bytes(song.midi())
        made.append(f"{stem}.mid")
        if not a.no_audio:
            try:
                import numpy  # noqa: F401
            except ImportError:
                print("numpy is not installed, so there are no audio tracks. The MIDI file plays the same song.")
            else:
                for part, guide in (("guide", True), ("backing", False)):
                    data, rate = render(song, guide)
                    made.append(save_audio(data, rate, out / f"{stem}-{part}").name)
        print("Made in", out.as_posix() + ":", ", ".join(made))
        return 0
    except (SongError, OSError, UnicodeDecodeError) as e:
        print("FIX:", e)
        return 1


if __name__ == "__main__":
    sys.exit(main())
