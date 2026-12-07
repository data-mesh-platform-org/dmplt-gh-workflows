#!/usr/bin/env python
"""Validate a data product's odps.yaml, then print its tier for the CI gates.

Usage: python scripts/validate_odps.py <odps.yaml> [<.dmplt/platform.yaml>]

odps.yaml must validate against the official ODPS v1.1.0 JSON Schema
(schemas/, the same file the Data Mesh Platform validates its export with) and
follow the two prose rules the schema does not encode: at least one output
port, and a status among the five ODPS values. Both files are written by the
platform. With platform.yaml, the product's tier (1-4) is printed on success.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import jsonschema
import yaml

SCHEMA_PATH = Path(__file__).resolve().parents[1] / "schemas" / "odps-json-schema-v1.1.0.json"
STATUSES = ("proposed", "draft", "active", "deprecated", "retired")
TIERS = (1, 2, 3, 4)
NO_OUTPUT = "A data product needs at least one output port"


def validate(doc: dict[str, Any], schema: dict[str, Any]) -> list[str]:
    """One message per problem, written for a person."""
    validator = jsonschema.validators.validator_for(schema)(schema)
    problems = [
        f"{'/'.join(map(str, e.absolute_path)) or 'document'}: {e.message}"
        for e in sorted(validator.iter_errors(doc), key=lambda e: list(e.absolute_path))
    ]
    if not doc.get("outputPorts"):
        problems.append(NO_OUTPUT)
    status = doc.get("status")
    if status is not None and status not in STATUSES:
        problems.append(f"status '{status}' must be one of: {', '.join(STATUSES)}")
    return problems


def _load(path: Path, what: str) -> Any:
    if not path.exists():
        raise SystemExit(f"ERROR: {path.as_posix()} not found: {what}")
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _tier(platform_path: Path) -> int:
    platform = _load(
        platform_path, "the Data Mesh Platform writes .dmplt/platform.yaml with the product's tier"
    )
    tier = (platform or {}).get("tier")
    if tier not in TIERS:
        raise SystemExit(f"ERROR: {platform_path.as_posix()}: tier must be 1, 2, 3 or 4, got {tier!r}")
    return tier


def main(argv: list[str]) -> int:
    if not 1 <= len(argv) <= 2:
        print(__doc__, file=sys.stderr)
        return 2
    odps_path = Path(argv[0])
    doc = _load(odps_path, "the Data Mesh Platform writes odps.yaml, the product's ODPS document")
    problems = validate(doc if isinstance(doc, dict) else {}, json.loads(SCHEMA_PATH.read_text()))
    if problems:
        for problem in problems:
            print(f"ERROR: {problem}", file=sys.stderr)
        return 1
    if len(argv) == 2:
        print(_tier(Path(argv[1])))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
