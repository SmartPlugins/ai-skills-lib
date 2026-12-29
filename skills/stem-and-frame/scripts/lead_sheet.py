#!/usr/bin/env python3
"""Turn a song file into a lead sheet: words, notes and beats, line by line, in Markdown.

    python lead_sheet.py song.txt -o "Song name - lead sheet.md"
    python lead_sheet.py song.txt --check          only report, write nothing

The song file is described in references/lead-sheet.md. Standard library only.
It checks what can be counted: one note for each syllable, and whole bars. It can't hear
whether a tune is right, and it never fills in a key, tempo or note that the file leaves out.
"""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lyric_meter import english_word, indic, word_aksharas  # noqa: E402

HEAD = ("title", "key", "scale", "tempo", "meter", "count-in", "sa", "basis",
        "notation", "language", "feel", "style", "drone", "groove", "range")     # the last row: accepted, not printed
NOTE = re.compile(r"(?:[A-G][#b]?-?\d|(?:S|P|[RGMDN][123])(?:'{0,2}|,{0,2}))")
EPS = 1e-3


def beats(text, where):
    try:
        a, _, b = text.partition("/")
        v = float(a) / float(b or 1)
    except (ValueError, ZeroDivisionError):
        v = 0
    if not 0 < v <= 256:
        sys.exit(f"{where}: '{text}' is not a length in beats")
    return v


def seconds(text, where):
    m = re.fullmatch(r"(\d+):(\d\d(?:\.\d+)?)", text)
    if not m:
        sys.exit(f"{where}: '{text}' is not a time such as 1:17")
    return int(m[1]) * 60 + float(m[2])


def clock(t):
    t = int(t + 0.5)
    return f"{t // 60}:{t % 60:02d}"


def show(v):
    if abs(v * 4 - round(v * 4)) < EPS:
        return f"{v:g}"
    return f"{round(v * 3)}/3" if abs(v * 3 - round(v * 3)) < EPS else f"{v:.2f}"


def syllables(words):
    """Split a line for the table. Indian scripts split themselves; elsewhere a hyphen splits, -- is a real one."""
    out, unsplit = [], []
    for word in words.split():
        if not re.search(r"\w", word):
            if out:                                     # a dash or danda standing alone
                out[-1] += " " + word
            continue
        for part in (p.replace("\0", "-") for p in word.replace("--", "\0").split("-") if p):
            if any(indic(c) for c in part):
                units = [u[0] for u in word_aksharas(part)]
                units[0] = re.match(r"[^\w]*", part)[0] + units[0]
                units[-1] += re.search(r"[^\w\u0900-\u0D7F]*$", part)[0]
                out += units
            else:
                out.append(part)
                if "-" not in word and word.isascii() and english_word(word) > 1:
                    unsplit.append(word.strip(".,;:!?\"'()"))
    return out, unsplit


def plain(words):
    return re.sub(r"\s+", " ", words.replace("--", "\0").replace("-", "").replace("\0", "-")).strip()


def read(text):
    head, sections = {}, []
    for no, raw in enumerate(text.splitlines(), 1):
        line, where = raw.strip(), f"line {no}"
        if not line or line.startswith("#"):
            continue
        m = re.fullmatch(r"\[(.+?)(?:\s*@\s*([\d:.]+))?\]", line)
        if m:
            sections.append({"name": m[1], "at": seconds(m[2], where) if m[2] else None, "units": [], "where": where})
            continue
        key, colon, value = (s.strip() for s in line.partition(":"))
        key = key.lower()
        if not colon:
            sys.exit(f"{where}: expected 'something: value', got '{line[:40]}'")
        if not sections:
            if key not in HEAD:
                sys.exit(f"{where}: '{key}' is not a setting. Use one of: {', '.join(HEAD)}")
            head[key] = value
        elif key in ("words", "music"):
            sections[-1]["units"].append({"kind": key, "text": value, "where": where})
        elif key == "about":
            sections[-1]["units"].append({"kind": key, "text": value, "where": where})
        elif key in ("notes", "chords", "say", "meaning"):
            if not sections[-1]["units"]:
                sys.exit(f"{where}: put 'words:' or 'music:' before '{key}:'")
            unit = sections[-1]["units"][-1]
            unit[key] = (unit.get(key, "") + " " + value).strip()
        else:
            sys.exit(f"{where}: '{key}' is not one of words, notes, chords, say, meaning, music, about")
    if not sections:
        sys.exit("There are no sections. Start one with [Verse 1].")
    seen = {}
    for s in sections:                                  # an empty section repeats the earlier one of its name
        name = s["name"].lower()
        base = re.sub(r"\s*\d+$", "", name)
        if s["units"]:
            seen[name] = s["units"]
            seen.setdefault(base, s["units"])
        elif name in seen or base in seen:
            s["units"], s["repeat"] = seen.get(name) or seen[base], True
        else:
            sys.exit(f"{s['where']}: [{s['name']}] is empty and there is no earlier one to repeat")
    return head, sections


def measure(unit, bar, problems):
    """Work out the table cells and the length in beats. None means the length isn't known."""
    where, cells, at = unit["where"], [], 0.0
    for tok in unit.get("notes", "").split():
        if tok == "|":
            if bar and abs(at / bar - round(at / bar)) * bar > EPS:
                problems.append(f"{where}: a bar line falls after {at:g} beats, but bars are {bar}")
            continue
        name, _, length = tok.partition(":")
        length = beats(length or "1", where)
        held = name.startswith("~")
        name = name.lstrip("~")
        if name not in ("_", "?") and not NOTE.fullmatch(name):
            sys.exit(f"{where}: '{name}' is not a note such as F#4, G3 (sargam), N3, or S'. Use _ for a rest, ? for a gap to ask about")
        cells.append(["" if name in ("_", "?") else "~" if held else None, "rest" if name == "_" else name, show(length)])
        at += length
    if unit["kind"] == "words" and cells:
        sylls, unsplit = syllables(unit["text"])
        starts = [c for c in cells if c[0] is None]
        if len(sylls) != len(starts):
            hint = f" Split with hyphens: {', '.join(unsplit[:4])}." if unsplit else ""
            problems.append(f"{where}: {len(sylls)} syllables but {len(starts)} notes that start one.{hint} "
                            f"Syllables: {' '.join(sylls)}")
        for c, s in zip(starts, sylls):
            c[0] = s
    for c in cells:
        c[0] = c[0] or ""
    chord_bars = [b for b in unit.get("chords", "").strip("| ").split("|") if b.strip()]
    bars = re.fullmatch(r"(\d+)\s*bars?", unit["text"]) if unit["kind"] == "music" else None
    if not cells and bar:
        at = bar * (int(bars[1]) if bars else len(chord_bars))
    if bar and abs(at / bar - round(at / bar)) * bar > EPS:
        problems.append(f"{where}: lasts {at:g} beats, which is not a whole number of {bar}-beat bars")
    elif bar and chord_bars and len(chord_bars) != round(at / bar):
        problems.append(f"{where}: {len(chord_bars)} bars of chords over {at / bar:g} bars of music")
    return cells, at or None


def build(head, sections):
    problems, notices, used = [], [], []
    meter = re.fullmatch(r"(\d+)/(\d+)", head.get("meter", ""))
    if head.get("meter") and not meter:
        sys.exit("meter should look like 4/4 or 5/8")
    bar = int(meter[1]) if meter else 0
    beat = 60 / beats(head["tempo"], "tempo") if head.get("tempo") else 0
    count_in = int(head.get("count-in") or 0) * bar
    body, now, bare, open_spots = [], count_in * beat, 0, 0
    for i, s in enumerate(sections):
        if s["at"] is not None:                         # a time read from the recording wins over the count
            if now is not None and i and abs(s["at"] - now) > 2:
                notices.append(f"[{s['name']}] is marked {clock(s['at'])} but the beats put it at {clock(now)}")
            now = s["at"]
        start = 0 if i == 0 and s["at"] is None and beat else now if beat or s["at"] is not None else None
        body += [f"## {s['name']}" + (f"  ({clock(start)})" if start is not None else ""), ""]
        described = all(u["kind"] == "about" for u in s["units"])
        for u in s["units"]:
            if u["kind"] == "about":
                body += [u["text"], ""]
                now = None if described else now        # a section with nothing but a description has no known length
                continue
            cells, length = measure(u, bar, [] if s.get("repeat") else problems)
            now = now + length * beat if now is not None and length and beat else None
            used += [c[1] for c in cells if c[1] not in ("rest", "?")]
            open_spots += sum(c[1] == "?" for c in cells)
            if u["kind"] == "words":
                body += [f"**{plain(u['text'])}**", ""]
                body += [x for k in ("say", "meaning") if u.get(k) for x in ("*" + (plain(u[k]) if k == "say" else u[k]) + "*", "")]
                bare += not cells
            else:
                body += ["**Music**", ""]
            if u.get("chords"):
                body += ["Chords: " + u["chords"].strip("| ").replace("|", "\\|"), ""]
            if cells:
                rows = ["| " + " | ".join(c[k] or " " for c in cells) + " |" for k in range(3)]
                body += [rows[0], "|" + "---|" * len(cells), *rows[1:], ""]
    facts = []
    if head.get("key"):
        facts.append(f"Key {head['key']}" + (f", {head['scale']}" if head.get("scale") else "") + ".")
    elif head.get("scale"):
        facts.append(f"Scale {head['scale']}.")
    if meter or beat:
        facts.append(" at ".join(x for x in (head.get("meter"), f"{head['tempo']} beats a minute" if beat else "") if x) + ".")
    if now is not None and now > 0:
        facts.append(clock(now) + (" with the count-in." if count_in else "."))
    sargam = bool(head.get("sa")) or head.get("notation", "").lower() == "sargam" or any(n[0] in "SRMPN" or n[1:2] in ("'", ",") for n in used)
    top = [f"# {head.get('title', 'Untitled')}", "", " ".join(facts), ""] if facts else [f"# {head.get('title', 'Untitled')}", ""]
    if sargam:
        if not head.get("sa"):
            problems.append("sargam notes need 'sa:' at the top, such as sa: F3, or nobody can tell where to start")
        top += [f"S = {head.get('sa')}. A comma is the octave below, an apostrophe the octave above.", ""]
    if head.get("basis"):
        top += [head["basis"], ""]
    if used:
        notices.append("Notes used: " + ", ".join(sorted(set(used))) + ". Compare them with the scale.")
    if open_spots:
        notices.append(f"{open_spots} spot(s) marked ? on the sheet. Ask the user about each one.")
    if bare:
        notices.append(f"{bare} sung line(s) have no notes, so the sheet shows only their words.")
    return "\n".join(top + body).rstrip() + "\n", problems, notices


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("song")
    ap.add_argument("-o", "--out", default="lead-sheet.md")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    sheet, problems, notices = build(*read(Path(a.song).read_text(encoding="utf-8-sig")))
    for p in problems:
        print("FIX  ", p)
    for n in notices:
        print("note ", n)
    if problems:
        print(f"{len(problems)} to fix. Nothing written.")
        return 1
    if not a.check:
        Path(a.out).write_text(sheet, encoding="utf-8")
        print(f"wrote {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
