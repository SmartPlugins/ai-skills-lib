#!/usr/bin/env python3
"""Turn a timeline into a karaoke-style read-along page with no audio.

    python build_reader.py timeline.json -o page.html --title "Song name" [--subtitle "..."]
                           [--layout side|one] [--meaning verse|line|end] [--taps taps.json]

Make the timeline with make_timeline.py. --taps takes the numbers copied from the page's
Set timing button and makes them permanent. The page is one file that opens in any browser.
"""
import argparse
import html
import json
import sys
from pathlib import Path


def retime(rows, taps):
    if len(taps) != len(rows):
        sys.exit(f"The taps cover {len(taps)} rows but the timeline has {len(rows)}.")
    for r, (a, b) in zip(rows, taps):
        if b <= a:
            sys.exit(f"A tapped row ends before it starts, at {a} s.")
        k = (b - a) / ((r["end"] - r["start"]) or 1)
        for w in r.get("words", []):
            w[0], w[1] = round(a + (w[0] - r["start"]) * k, 2), round(a + (w[1] - r["start"]) * k, 2)
        r["start"], r["end"] = a, b


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("timeline")
    ap.add_argument("-o", "--out", default="read-along.html")
    ap.add_argument("--title", required=True)
    ap.add_argument("--subtitle", default="")
    ap.add_argument("--layout", choices=["side", "one"], default="side")
    ap.add_argument("--meaning", choices=["verse", "line", "end"], default="verse")
    ap.add_argument("--taps")
    a = ap.parse_args()
    t = json.loads(Path(a.timeline).read_text(encoding="utf-8"))
    if a.taps:
        taps = json.loads(Path(a.taps).read_text(encoding="utf-8"))
        retime(t["rows"], taps)
        t["duration"] = max(b for _, b in taps)
    last = 0
    for r in t["rows"]:
        if r["end"] <= r["start"] or r["start"] < last - 0.05:
            sys.exit(f"Rows overlap or run backwards near {r['start']} s. Fix the timeline first.")
        last = r["start"]
    data = {"title": a.title, "subtitle": a.subtitle, "layout": a.layout, "meaning": a.meaning,
            "duration": t["duration"], "sections": t["sections"], "rows": t["rows"]}
    page = (Path(__file__).resolve().parent.parent / "assets" / "reader.html").read_text(encoding="utf-8")
    page = page.replace("__TITLE__", html.escape(a.title), 1)
    page = page.replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("<", "\\u003c"), 1)
    Path(a.out).write_text(page, encoding="utf-8")
    print(f"wrote {a.out}: {sum(r['kind'] == 'line' for r in t['rows'])} lines, {t['duration']:.0f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
