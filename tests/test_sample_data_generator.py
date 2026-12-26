from __future__ import annotations

import csv
import subprocess
import sys
from pathlib import Path


def test_sample_generator_creates_no_default_login_accounts(tmp_path):
    repository = Path(__file__).resolve().parents[1]
    output = tmp_path / "generated"
    result = subprocess.run(
        [
            sys.executable,
            str(repository / "scripts" / "generate_sample_data.py"),
            "--rows",
            "0",
            "--output-dir",
            str(output),
        ],
        cwd=repository,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    with (output / "users.csv").open(newline="", encoding="utf-8") as stream:
        assert list(csv.reader(stream)) == [["Username", "Password", "Role"]]
