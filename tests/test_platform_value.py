"""scripts/platform_value.py: one value of .dmplt/platform.yaml, for the workflows."""

import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "platform_value.py"


def run(*args):
    return subprocess.run(  # noqa: S603 - the script under test
        [sys.executable, str(SCRIPT), *args], capture_output=True, text=True, check=False
    )


def platform(tmp_path, text):
    path = tmp_path / "platform.yaml"
    path.write_text(text, encoding="utf-8")
    return str(path)


def test_prints_a_present_key(tmp_path):
    path = platform(
        tmp_path,
        "product_id: p1\ntier: 3\ndomain_id: d1\n"
        "databricks:\n  dev:\n    client_id: 0b6c1d6e-app\n",
    )
    result = run(path, "databricks.dev.client_id")
    assert (result.returncode, result.stdout) == (0, "0b6c1d6e-app\n")


def test_a_missing_key_prints_nothing(tmp_path):
    path = platform(tmp_path, "product_id: p1\ntier: 3\n")
    result = run(path, "databricks.dev.client_id")
    assert (result.returncode, result.stdout) == (0, "")


def test_a_key_under_a_scalar_prints_nothing(tmp_path):
    path = platform(tmp_path, "databricks: none\n")
    result = run(path, "databricks.dev.client_id")
    assert (result.returncode, result.stdout) == (0, "")


def test_an_unreadable_file_exits_2(tmp_path):
    result = run(str(tmp_path / "missing.yaml"), "databricks.dev.client_id")
    assert result.returncode == 2
    assert "missing.yaml" in result.stderr


def test_a_file_that_is_not_yaml_exits_2(tmp_path):
    path = platform(tmp_path, "databricks: [unclosed\n")
    assert run(path, "databricks.dev.client_id").returncode == 2
