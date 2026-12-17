#!/usr/bin/env python
"""Print one value of a product's .dmplt/platform.yaml.

Usage: python scripts/platform_value.py <platform.yaml> <dotted.key>

Prints the value at the dotted key (e.g. databricks.dev.client_id), or nothing
when the file does not have it, and exits 0: a repository scaffolded before a
key existed falls back to the organization's default. Exits 2 when the file
cannot be read or is not YAML. The Data Mesh Platform writes the file.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import yaml


def value_at(doc: Any, dotted: str) -> Any:
    for part in dotted.split("."):
        if not isinstance(doc, dict):
            return None
        doc = doc.get(part)
    return doc


def main(path: str, dotted: str) -> int:
    try:
        doc = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as error:
        print(f"cannot read {path}: {error}", file=sys.stderr)
        return 2
    found = value_at(doc, dotted)
    if found is not None and not isinstance(found, (dict, list)):
        print(found)
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__.strip().splitlines()[2], file=sys.stderr)
        sys.exit(2)
    sys.exit(main(sys.argv[1], sys.argv[2]))
