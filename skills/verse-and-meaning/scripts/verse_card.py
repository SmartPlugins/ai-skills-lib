#!/usr/bin/env python3
"""Set a verse on a picture, as one HTML file that opens in any browser.

    python verse_card.py verse.txt --image background.png -o card.html [--place top|middle|bottom]

verse.txt: the verse, then optional parts, each after a line with only --- :
the verse / transliteration / meaning / source. The browser draws the words, so every script is shaped
correctly; image models misspell Indian scripts. Save it as a picture with a screenshot or Print.
Without --image the card has a plain background. Standard library only.
"""
import argparse
import base64
import html
import sys
from pathlib import Path

KINDS = {b"\x89PNG": "png", b"\xff\xd8\xff": "jpeg", b"RIFF": "webp"}
FONTS = ('"Noto Serif Telugu","Noto Serif Devanagari","Noto Serif Kannada","Noto Serif Malayalam","Noto Serif Gujarati",'
         '"Nirmala UI","Kohinoor Telugu","Kohinoor Devanagari",Georgia,serif')
PAGE = """<!DOCTYPE html>
<html lang="und"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>__TITLE__</title>
<style>
*{box-sizing:border-box}html{background:#111}body{margin:0;min-height:100vh;display:grid;place-items:center}
main{position:relative;width:min(100vw,calc(100vh*__RATIO__));aspect-ratio:__RATIO__;overflow:hidden;container-type:inline-size;background:#23313a;color:#fff;font-family:__FONTS__}
img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
div{position:absolute;inset:0;display:flex;flex-direction:column;justify-content:__PLACE__;padding:9cqw 8cqw;text-align:center;background:__SHADE__;text-shadow:0 1px 10px #000c}
p{margin:0 0 3.5cqw;white-space:pre-line;text-wrap:balance;overflow-wrap:anywhere}
.v{font-size:__SIZE__cqw;line-height:1.5;font-weight:600}.t{font-size:3.6cqw;line-height:1.45;font-style:italic}.m{font-size:3.8cqw;line-height:1.45}.s{font-size:2.8cqw;margin:0}
@media print{html{background:none}*{print-color-adjust:exact;-webkit-print-color-adjust:exact}}
</style></head><body><main>__IMG__<div>__TEXT__</div></main></body></html>
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("verse")
    ap.add_argument("--image")
    ap.add_argument("-o", "--out", default="verse-card.html")
    ap.add_argument("--place", choices=["top", "middle", "bottom"], default="middle")
    ap.add_argument("--ratio", default="832/1216", help="width/height, default 832/1216")
    a = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        w, h = (float(x) for x in a.ratio.split("/"))
        assert w > 0 and h > 0
    except (ValueError, AssertionError):
        ap.error("--ratio should look like 832/1216")
    parts, cur = [], []
    for line in Path(a.verse).read_text(encoding="utf-8-sig").splitlines() + ["---"]:
        if line.strip() == "---":
            parts.append("\n".join(cur).strip())
            cur = []
        else:
            cur.append(line.rstrip())
    if not parts[0]:
        ap.error("the verse is empty")
    img = ""
    if a.image:
        data = Path(a.image).read_bytes()
        kind = next((k for m, k in KINDS.items() if data.startswith(m)), None)
        if not kind:
            ap.error("the image should be PNG, JPEG or WebP")
        img = f'<img alt="" src="data:image/{kind};base64,{base64.b64encode(data).decode()}">'
    longest = max(len(x) for x in parts[0].splitlines())
    size = max(3.6, min(7.0, 170 / max(longest, 1)))          # long lines get smaller letters
    text = "".join(f'<p class="{c}">{html.escape(p)}</p>' for c, p in zip("vtms", parts) if p)
    shade = {"top": "linear-gradient(#000b,#0000 75%)", "bottom": "linear-gradient(#0000 25%,#000b)", "middle": "#0006"}[a.place]
    page = PAGE
    for k, v in {"TITLE": html.escape(parts[0].splitlines()[0]), "RATIO": f"{w / h:.4f}", "FONTS": FONTS, "SHADE": shade, "SIZE": f"{size:.2f}",
                 "PLACE": {"top": "flex-start", "middle": "center", "bottom": "flex-end"}[a.place]}.items():
        page = page.replace(f"__{k}__", v)
    page = page.replace("__TEXT__", text, 1).replace("__IMG__", img, 1)
    Path(a.out).write_text(page, encoding="utf-8")
    print(f"wrote {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
