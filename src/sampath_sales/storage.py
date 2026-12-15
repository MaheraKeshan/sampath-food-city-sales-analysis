"""Writing CSV files. Reading lives in ``data_loader``."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Iterable, Sequence


def ensure_csv(file_path: str | Path, headers: Sequence[str]) -> None:
    """Create the file (and parent folders) with a header row if it does not exist."""
    path = Path(file_path)
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open(mode="w", newline="", encoding="utf-8") as file:
        csv.writer(file).writerow(headers)


def append_rows(
    file_path: str | Path, rows: Iterable[Sequence], headers: Sequence[str]
) -> None:
    """Append rows to a CSV file, creating it with headers first if needed.

    Appending (rather than deleting and rewriting the file) means a crash can never
    lose existing records.
    """
    ensure_csv(file_path, headers)
    with Path(file_path).open(mode="a", newline="", encoding="utf-8") as file:
        csv.writer(file).writerows(rows)
