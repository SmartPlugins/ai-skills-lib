#!/usr/bin/env python3
"""Validate the root plugin.json against the JSON Schema it declares in $schema.

Needs the `jsonschema` package (pip install jsonschema) and network access to
fetch the schema. Clients reject a plugin whose declared schema version they
do not support, so the version in $schema matters as much as the fields.
"""
import json
import sys
import urllib.request
from pathlib import Path

import jsonschema

ROOT = Path(__file__).resolve().parent.parent


def main():
    manifest = json.loads((ROOT / "plugin.json").read_text(encoding="utf-8"))
    schema_url = manifest.get("$schema")
    if not schema_url:
        print("plugin.json has no $schema", file=sys.stderr)
        return 1
    with urllib.request.urlopen(schema_url, timeout=30) as response:
        schema = json.load(response)
    try:
        jsonschema.validate(manifest, schema)
    except jsonschema.ValidationError as error:
        print(f"plugin.json is invalid against {schema_url}: {error.message}", file=sys.stderr)
        return 1
    print(f"plugin.json is valid against {schema_url}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
