"""CSV report output helpers."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Iterable, Sequence


def _spreadsheet_safe(value):
    """Prevent CSV text cells from being interpreted as spreadsheet formulas."""
    if isinstance(value, str) and value.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + value
    return value


def export_csv_report(
    file_path: str | Path, headers: Sequence[str], rows: Iterable[Sequence[object]]
) -> Path:
    """Create a new CSV report without overwriting an existing file."""
    path = Path(file_path).expanduser()
    if path.suffix.lower() != ".csv":
        raise ValueError("Report filename must have a .csv extension.")
    path.parent.mkdir(parents=True, exist_ok=True)
    created = False
    try:
        with path.open("x", newline="", encoding="utf-8") as output:
            created = True
            writer = csv.writer(output)
            writer.writerow(headers)
            writer.writerows(
                tuple(_spreadsheet_safe(value) for value in row) for row in rows
            )
    except Exception:
        if created:
            path.unlink(missing_ok=True)
        raise
    return path
