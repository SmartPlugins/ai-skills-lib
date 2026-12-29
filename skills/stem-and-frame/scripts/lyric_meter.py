#!/usr/bin/env python3
"""Count the length of each lyric line. Standard library only.

    python lyric_meter.py lyrics.txt                  (or - for stdin)
    python lyric_meter.py lyrics.txt --group 5        does each line fit groups of 5 matras?
    python lyric_meter.py new.txt --compare old.txt   line lengths side by side, same order

Indic scripts: aksharas and matras (laghu = 1, guru = 2; pattern shown as l and G).
Latin script: approximate English syllables. Transliterated Indian text is only a rough count.
Section tags such as [Verse 1] are kept as headings. "end" is the last sound, a hint for rhyme.
Sung length can differ: singers stretch and drop vowels.
"""
import argparse
import re
import sys

BLOCKS = [(0x0900, "deva"), (0x0980, "beng"), (0x0A80, "gujr"), (0x0B80, "taml"),
          (0x0C00, "telu"), (0x0C80, "knda"), (0x0D00, "mlym")]


def indic(ch):
    """Return (block name, offset inside the block) or None."""
    c = ord(ch)
    for base, name in BLOCKS:
        if base <= c < base + 0x80:
            return name, c - base
    return None


def word_aksharas(word):
    """Split a word into [text, long?, conjunct onset?]; a trailing bare consonant closes the last one."""
    out, onset, killed = [], [], False
    for ch in word:
        hit = indic(ch)
        if not hit:
            continue
        name, o = hit
        # e and o are long in Devanagari, Bengali and Gujarati; the southern scripts have short forms
        south = name in ("telu", "knda", "taml", "mlym")
        is_cons = 0x15 <= o <= 0x39 or 0x58 <= o <= 0x5F
        if 0x05 <= o <= 0x14 or o in (0x60, 0x61):
            long = o in (0x06, 0x08, 0x0A, 0x0F, 0x10, 0x13, 0x14, 0x60) and not (south and o in (0x0E, 0x12))
            out.append([ch, long, False])
            killed = False
        elif is_cons:
            if killed and onset:
                onset.append(ch)
                out[-1][0] += ch
                out[-1][2] = True
            else:
                onset = [ch]
                out.append([ch, False, False])
            killed = False
        elif o == 0x4D and out:
            out[-1][0] += ch
            killed = True
        elif 0x3E <= o <= 0x4C or o in (0x55, 0x56, 0x57, 0x62, 0x63):
            if out:
                out[-1][0] += ch
                if o in (0x3E, 0x40, 0x42, 0x44, 0x47, 0x48, 0x4B, 0x4C, 0x56):
                    out[-1][1] = True
        elif o in (0x02, 0x03) and out:
            out[-1][0] += ch
            out[-1][1] = True
        elif o == 0x01 and out:
            out[-1][0] += ch
    if killed and len(out) > 1:      # word ends in a bare consonant
        tail = out.pop()
        out[-1][0] += tail[0]
        out[-1][1] = True
    return out


def indic_line(line):
    units = []
    for word in line.split():
        a = word_aksharas(word)
        for i, u in enumerate(a):    # a conjunct makes the syllable before it heavy
            heavy = u[1] or (i + 1 < len(a) and a[i + 1][2])
            units.append((u[0], heavy))
    pattern = "".join("G" if h else "l" for _, h in units)
    return len(units), sum(2 if h else 1 for _, h in units), pattern, units[-1][0] if units else ""


def english_word(word):
    w = re.sub(r"[^a-z]", "", word.lower())
    if not w:
        return 0
    n = len(re.findall(r"[aeiouy]+", w))
    if w.endswith("e") and not re.search(r"[^aeiouy]le$", w) and n > 1 and not re.search(r"[aeiouy]e$", w):
        n -= 1
    if re.search(r"[^aeioutd]ed$", w) and n > 1:
        n -= 1
    return max(n, 1)


def fit_groups(pattern, size):
    """Split a guru and laghu pattern into groups of `size` matras. Return (text, fits)."""
    groups, cur, total = [], "", 0
    for c in pattern:
        cur += c
        total += 2 if c == "G" else 1
        if total == size:
            groups.append(cur)
            cur, total = "", 0
        elif total > size:
            return "|".join(groups + [cur]) + f" crosses group {len(groups) + 1}", False
    if cur:
        groups.append(cur + f" (+{size - total} held or rest)")
    return "|".join(groups), True


def read(path):
    if path == "-":
        return sys.stdin.buffer.read().decode("utf-8-sig")
    with open(path, encoding="utf-8-sig") as f:
        return f.read()


def measure(text):
    """Return a list of dicts for lyric lines, and strings for headings and blank lines."""
    out = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or re.fullmatch(r"\[.*\]", line):
            out.append(line)
        elif any(indic(c) for c in line):
            count, matras, pattern, end = indic_line(line)
            out.append({"count": count, "matras": matras, "pattern": pattern, "end": end})
        else:
            words = re.findall(r"[^\W\d_]+(?:['\u2019][^\W\d_]+)*", line)
            end = re.sub(r"[^a-z]", "", words[-1].lower())[-3:] if words else ""
            out.append({"count": sum(map(english_word, words)), "words": len(words), "end": end})
    return out


def show(row):
    if "matras" in row:
        return f"{row['count']} aksharas, {row['matras']} matras"
    return f"{row['count']} syllables"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--group", type=int, choices=range(3, 9), metavar="3-8")
    ap.add_argument("--compare", metavar="ORIGINAL")
    a = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    rows = measure(read(a.file))
    if a.compare:
        new = [r for r in rows if isinstance(r, dict)]
        old = [r for r in measure(read(a.compare)) if isinstance(r, dict)]
        for i, (n, o) in enumerate(zip(new, old), 1):
            key = "matras" if "matras" in n and "matras" in o else "count"
            gap = n[key] - o[key]
            print(f"line {i}: new {show(n)}; original {show(o)}{'  CHECK' if abs(gap) > 2 else ''}")
        if len(new) != len(old):
            print(f"line totals differ: new {len(new)}, original {len(old)}")
        return 0
    n = misses = 0
    for row in rows:
        if isinstance(row, str):
            print(row)
            n = 0
            continue
        n += 1
        if "matras" in row:
            text = f"L{n}: {show(row)}, {row['pattern']}, end {row['end']}"
            if a.group:
                groups, ok = fit_groups(row["pattern"], a.group)
                misses += not ok
                text += f"  [{groups}]"
        else:
            text = f"L{n}: {show(row)}, {row['words']} words, end {row['end']}"
        print(text)
    if a.group:
        print(f"\n{misses} line(s) cross a group of {a.group}. Singers can stretch vowels, so a miss is a prompt to check, not an error.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
