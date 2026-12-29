#!/usr/bin/env python3
"""Check the ComfyUI workflows that skills carry. Standard library only.

Every link must point at a real node, every setting at a real input, every model file must be listed
with its download address, and the runner must be the same file in each skill.
"""
import json
import sys
from pathlib import Path

SKILLS = Path(__file__).resolve().parent.parent / "skills"


def check(folder):
    bad = []
    index = json.loads((folder / "index.json").read_text(encoding="utf-8"))
    listed = {e["file"] for e in index.values()} | {"index.json"}
    bad += [f"{p.name} is not in index.json" for p in folder.glob("*.json") if p.name not in listed]
    for name, e in index.items():
        graph = json.loads((folder / e["file"]).read_text(encoding="utf-8"))
        for node, n in graph.items():
            for field, v in n["inputs"].items():
                if isinstance(v, list) and v[0] not in graph:
                    bad.append(f"{name}: node {node} {field} points at missing node {v[0]}")
                if isinstance(v, str) and v.endswith((".safetensors", ".gguf")) and v not in {m["file"] for m in e["models"]}:
                    bad.append(f"{name}: {v} is not in its model list")
        for key, s in e["settings"].items():
            for spot in s["to"]:
                node, field = spot.split(".", 1)
                if field not in graph.get(node, {}).get("inputs", {}):
                    bad.append(f"{name}: setting {key} points at missing {spot}")
        for m in e["models"]:
            if not m["url"].startswith("https://") or not m["url"].endswith("/" + m["file"]):
                bad.append(f"{name}: the address for {m['file']} does not match it")
    return [f"{folder.parent.name}: {b}" for b in bad]


def main():
    folders = sorted(SKILLS.glob("*/workflows"))
    problems = [b for f in folders for b in check(f)]
    runners = {(f.parent / "scripts" / "comfy.py").read_bytes().replace(b"\r\n", b"\n") for f in folders}
    if len(runners) != 1:
        problems.append("scripts/comfy.py differs between skills")
    print("\n".join(problems) or f"Workflows in {len(folders)} skills are sound.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
