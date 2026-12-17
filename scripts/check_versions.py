#!/usr/bin/env python3
"""Fail when versions or plugin names differ across manifests, skills and the git tag.

Usage:
    python scripts/check_versions.py            # manifests and skills must agree
    python scripts/check_versions.py v0.1.0     # ...and must also match this tag

Uses only the standard library.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def read_json(relative_path):
    return json.loads((ROOT / relative_path).read_text(encoding="utf-8"))


def skill_version(skill_file):
    """Return metadata.version from SKILL.md frontmatter (a quoted string)."""
    text = skill_file.read_text(encoding="utf-8")
    frontmatter = re.match(r"---\n(.*?)\n---\n", text, re.DOTALL)
    if not frontmatter:
        return None
    match = re.search(r'^metadata:\n(?:[ \t]+.*\n)*?[ \t]+version:\s*"([^"]+)"', frontmatter.group(1) + "\n", re.MULTILINE)
    return match.group(1) if match else None


def collect_versions():
    found = {
        ".claude-plugin/plugin.json": read_json(".claude-plugin/plugin.json").get("version"),
        "plugin.json": read_json("plugin.json").get("version"),
    }
    for plugin in read_json(".claude-plugin/marketplace.json").get("plugins", []):
        found[f".claude-plugin/marketplace.json ({plugin.get('name')})"] = plugin.get("version")
    for skill_file in sorted((ROOT / "skills").glob("*/SKILL.md")):
        found[skill_file.relative_to(ROOT).as_posix()] = skill_version(skill_file)
    return found


def check_names():
    """The bundle plugin and the marketplace must each have one name everywhere, or installs break."""
    marketplace = read_json(".claude-plugin/marketplace.json")["plugins"]
    names = {
        ".claude-plugin/plugin.json": read_json(".claude-plugin/plugin.json").get("name"),
        "plugin.json": read_json("plugin.json").get("name"),
        ".agents/plugins/marketplace.json": read_json(".agents/plugins/marketplace.json")["plugins"][0].get("name"),
        ".claude-plugin/marketplace.json (first entry)": marketplace[0].get("name"),
    }
    skill_names = {p.parent.name for p in (ROOT / "skills").glob("*/SKILL.md")}
    entry_names = {plugin.get("name") for plugin in marketplace[1:]}
    marketplace_names = {
        ".claude-plugin/marketplace.json": read_json(".claude-plugin/marketplace.json").get("name"),
        ".agents/plugins/marketplace.json": read_json(".agents/plugins/marketplace.json").get("name"),
    }
    marketplaces_agree = len(set(marketplace_names.values())) == 1
    ok = len(set(names.values())) == 1 and entry_names == skill_names and marketplaces_agree
    for source, name in names.items():
        print(f"{'ok' if len(set(names.values())) == 1 else 'MISMATCH':9} name {name}  {source}")
    print(f"{'ok' if entry_names == skill_names else 'MISMATCH':9} per-skill entries {sorted(entry_names)} vs skills {sorted(skill_names)}")
    for source, name in marketplace_names.items():
        print(f"{'ok' if marketplaces_agree else 'MISMATCH':9} marketplace {name}  {source}")
    return ok


def main(argv):
    names_ok = check_names()
    print()
    found = collect_versions()
    expected = argv[1].removeprefix("v") if len(argv) > 1 else None
    reference = expected or next(iter(found.values()))
    failed = False
    for source, version in found.items():
        status = "ok" if version == reference else "MISMATCH"
        failed = failed or version != reference
        print(f"{status:9} {version or '(missing)':10} {source}")
    print(f"\nreference version: {reference}" + (" (from tag)" if expected else " (first file)"))
    if failed or not names_ok:
        print("Versions or names differ. Update every file to match.", file=sys.stderr)
        return 1
    print("All versions match.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
