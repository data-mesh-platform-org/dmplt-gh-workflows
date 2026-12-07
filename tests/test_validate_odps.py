"""Tests for scripts/validate_odps.py, the descriptor check of the product CIs."""

import json
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from validate_odps import validate  # noqa: E402

SCHEMA = json.loads((ROOT / "schemas" / "odps-json-schema-v1.1.0.json").read_text())
VALID_PATH = ROOT / "tests" / "valid-odps.yaml"
PLATFORM_PATH = ROOT / "tests" / "platform.yaml"
VALID = yaml.safe_load(VALID_PATH.read_text(encoding="utf-8"))


def run_cli(*args):
    return subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "validate_odps.py"), *map(str, args)],
        capture_output=True,
        text=True,
    )


def test_valid_document_has_no_problems():
    assert validate(VALID, SCHEMA) == []


def test_no_output_port():
    problems = validate({**VALID, "outputPorts": []}, SCHEMA)
    assert "A data product needs at least one output port" in problems


def test_missing_output_ports_key():
    doc = {k: v for k, v in VALID.items() if k != "outputPorts"}
    assert "A data product needs at least one output port" in validate(doc, SCHEMA)


def test_unknown_status():
    assert any("status" in p for p in validate({**VALID, "status": "live"}, SCHEMA))


def test_platform_field_at_top_level_is_rejected():
    assert validate({**VALID, "tier": 2}, SCHEMA)


def test_cli_prints_the_tier_of_a_valid_product():
    result = run_cli(VALID_PATH, PLATFORM_PATH)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "3"


def test_cli_fails_on_an_invalid_document(tmp_path):
    bad = tmp_path / "odps.yaml"
    bad.write_text(yaml.safe_dump({**VALID, "status": "live"}), encoding="utf-8")
    result = run_cli(bad, PLATFORM_PATH)
    assert result.returncode == 1
    assert result.stderr.startswith("ERROR:")


def test_missing_platform_yaml_names_the_file(tmp_path):
    result = run_cli(VALID_PATH, tmp_path / ".dmplt" / "platform.yaml")
    assert result.returncode == 1
    assert ".dmplt/platform.yaml" in result.stderr
    assert "Traceback" not in result.stderr


def test_missing_odps_yaml_names_the_file(tmp_path):
    result = run_cli(tmp_path / "odps.yaml", PLATFORM_PATH)
    assert result.returncode == 1
    assert "odps.yaml" in result.stderr
    assert "Traceback" not in result.stderr


def test_unknown_tier_is_rejected(tmp_path):
    platform = tmp_path / "platform.yaml"
    platform.write_text("product_id: x\ntier: 7\n", encoding="utf-8")
    result = run_cli(VALID_PATH, platform)
    assert result.returncode == 1
    assert "tier" in result.stderr
