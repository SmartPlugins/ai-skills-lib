#!/usr/bin/env python3
"""Convert Indian-script text to another script or to English letters. Standard library only.

    python transliterate.py text.txt --to telugu
    python transliterate.py - --to english < text.txt
    python transliterate.py text.txt --to english --style scholarly      (IAST-like marks)
    python transliterate.py text.txt --to english --hindi                (drop the silent final a)

Reads Telugu, Devanagari (Hindi, Sanskrit), Kannada, Malayalam and Gujarati, mixed freely.
Writes any of those, or English letters. Other characters pass through unchanged.
This changes letters, not language: it does not translate.
"""
import argparse
import sys
import unicodedata

BASE = {"devanagari": 0x0900, "gujarati": 0x0A80, "telugu": 0x0C00, "kannada": 0x0C80, "malayalam": 0x0D00}
SHORT_E_O = {"telugu", "kannada", "malayalam"}          # scripts with separate short e and o
VIRAMA, ANUSVARA, VISARGA, CANDRABINDU, NUKTA, AVAGRAHA, OM = 0x4D, 0x02, 0x03, 0x01, 0x3C, 0x3D, 0x50

VOWELS = {0x05: "a", 0x06: "ā", 0x07: "i", 0x08: "ī", 0x09: "u", 0x0A: "ū", 0x0B: "ṛ", 0x60: "ṝ", 0x0C: "ḷ",
          0x0D: "ê", 0x0E: "e", 0x0F: "ē", 0x10: "ai", 0x11: "ô", 0x12: "o", 0x13: "ō", 0x14: "au"}
SIGNS = {0x3E: "ā", 0x3F: "i", 0x40: "ī", 0x41: "u", 0x42: "ū", 0x43: "ṛ", 0x44: "ṝ", 0x62: "ḷ",
         0x45: "ê", 0x46: "e", 0x47: "ē", 0x48: "ai", 0x49: "ô", 0x4A: "o", 0x4B: "ō", 0x4C: "au"}
CONSONANTS = dict(zip(range(0x15, 0x3A), (
    "k kh g gh ṅ c ch j jh ñ ṭ ṭh ḍ ḍh ṇ t th d dh n ṉ p ph b bh m y r ṟ l ḷ ḻ v ś ṣ s h").split()))
SIMPLE = {"ṛ\u200b": "r", "ṛh\u200b": "rh", "ā": "aa", "ī": "ee", "ū": "oo", "ṛ": "ru", "ṝ": "roo", "ḷ": "l", "ḻ": "zh", "ē": "e", "ō": "o", "ê": "e", "ô": "o",
          "ṅ": "n", "ñ": "n", "ṇ": "n", "ṉ": "n", "ṭ": "t", "ḍ": "d", "ṟ": "r", "ś": "sh", "ṣ": "sh", "ṃ": "m", "ḥ": "h", "m̐": "n"}
NUKTA_SOUNDS = {"k": "q", "kh": "kh", "g": "g", "j": "z", "ph": "f", "ḍ": "ṛ\u200b", "ḍh": "ṛh\u200b"}
CHILLU = {0x0D7A: "ണ", 0x0D7B: "ന", 0x0D7C: "ര", 0x0D7D: "ല", 0x0D7E: "ള", 0x0D7F: "ക"}


def locate(ch):
    """Return (script, offset) for a letter of a supported script, else None."""
    c = ord(ch)
    for name, base in BASE.items():
        if base <= c < base + 0x80 and unicodedata.name(ch, ""):
            return name, c - base
    return None


def prepare(text):
    text = unicodedata.normalize("NFC", text).replace("\u200c", "").replace("\u200d", "")
    out = []
    for ch in text:
        if ord(ch) in CHILLU:
            out.append(CHILLU[ord(ch)] + "\u0D4D")
        elif 0x0958 <= ord(ch) <= 0x095F:
            out.append(unicodedata.normalize("NFD", ch))
        else:
            out.append(ch)
    return "".join(out)


def to_script(text, target):
    base, out = BASE[target], []
    for ch in prepare(text):
        hit = locate(ch)
        if not hit or hit[0] == target or 0x64 <= hit[1] <= 0x65:
            out.append(ch)
            continue
        off = hit[1]
        if target not in SHORT_E_O:            # Hindi and Gujarati readers expect the ordinary e and o
            off = {0x0E: 0x0F, 0x12: 0x13, 0x46: 0x47, 0x4A: 0x4B}.get(off, off)
        else:
            off = {0x0D: 0x0E, 0x11: 0x12, 0x45: 0x46, 0x49: 0x4A}.get(off, off)
            if off == CANDRABINDU:
                off = ANUSVARA
            if off == NUKTA:
                continue
        if off == OM:
            om = chr(base + OM)
            out.append(om if unicodedata.name(om, "") and target != "telugu" else chr(base + 0x13) + chr(base + ANUSVARA))
            continue
        new = chr(base + off)
        if unicodedata.name(new, ""):
            out.append(new)
        elif off in (0x31, 0x34, 0x29):        # rare letters: use the nearest common one
            out.append(chr(base + {0x31: 0x30, 0x34: 0x33, 0x29: 0x28}[off]))
        else:
            out.append(ch)
    return "".join(out)


def to_latin(text, style="simple", hindi=False):
    text = prepare(text)
    out, pending, script = [], False, None      # pending: a consonant still carrying its inherent a
    letters = [(ch, locate(ch)) for ch in text]

    def word_length():
        n = 0
        for t in reversed(out):
            if not t or not t[0].isalpha():
                break
            n += 1
        return n

    def close(at_end):
        nonlocal pending
        if pending and not (hindi and at_end and script == "devanagari" and word_length() > 1):
            out.append("a")
        pending = False

    for i, (ch, hit) in enumerate(letters):
        if not hit or 0x64 <= hit[1] <= 0x65:
            close(True)
            out.append(ch)
            continue
        script, off = hit
        long_only = script not in SHORT_E_O     # e and o have one length here, so no mark is needed
        if off in CONSONANTS:
            close(False)
            out.append(CONSONANTS[off])
            pending = True
        elif off in SIGNS:
            pending = False
            s = SIGNS[off]
            out.append({"ē": "e", "ō": "o"}.get(s, s) if long_only else s)
        elif off == VIRAMA:
            pending = False
        elif off in VOWELS:
            close(False)
            s = VOWELS[off]
            out.append({"ē": "e", "ō": "o"}.get(s, s) if long_only else s)
        elif off in (ANUSVARA, CANDRABINDU):
            close(False)
            nxt = letters[i + 1][1] if i + 1 < len(letters) else None
            n = nxt[1] if nxt else None
            if style == "scholarly":
                out.append("ṃ" if off == ANUSVARA else "m̐")
            elif off == CANDRABINDU or (n is not None and 0x15 <= n <= 0x28) or (hindi and n is None):
                out.append("n")
            else:
                out.append("m")
        elif off == VISARGA:
            close(False)
            out.append("ḥ")
        elif off == AVAGRAHA:
            close(False)
            out.append("'")
        elif off == OM:
            close(False)
            out.append("oṃ" if style == "scholarly" else "om")
        elif 0x66 <= off <= 0x6F:
            close(True)
            out.append(str(off - 0x66))
        elif off == NUKTA:
            if out and pending:
                out[-1] = NUKTA_SOUNDS.get(out[-1], out[-1])
        else:
            out.append(ch)
    close(True)
    # The flapped Hindi sound is written with r; the marker keeps it apart from the vowel.
    if style == "scholarly":
        return "".join(out).replace("\u200b", "")
    simple = {**SIMPLE, **({"ṛ": "ri"} if hindi else {})}
    text = []
    for t in out:
        if t == "c":
            text.append("ch")
        elif t == "ch":
            text.append("chh")
        elif t in ("ṭh", "ḍh"):
            text.append(simple[t[0]] + "h")
        else:
            text.append(simple.get(t, t))
    return "".join(text)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file", help="UTF-8 text file, or - for stdin")
    ap.add_argument("--to", required=True, choices=[*BASE, "english"])
    ap.add_argument("--style", choices=["simple", "scholarly"], default="simple")
    ap.add_argument("--hindi", action="store_true")
    a = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if a.file == "-":
        text = sys.stdin.buffer.read().decode("utf-8-sig")
    else:
        with open(a.file, encoding="utf-8-sig") as f:
            text = f.read()
    print(to_latin(text, a.style, a.hindi) if a.to == "english" else to_script(text, a.to), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
