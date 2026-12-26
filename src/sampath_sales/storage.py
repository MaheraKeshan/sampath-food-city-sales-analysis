"""Writing CSV files. Reading lives in ``data_loader``."""

from __future__ import annotations

import csv
import os
import tempfile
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


def update_csv_row(
    file_path: str | Path,
    key_value: str,
    replacement: Sequence,
    headers: Sequence[str],
    key_column: int = 0,
) -> None:
    """Atomically replace exactly one row identified by a key-column value."""
    path = Path(file_path)
    ensure_csv(path, headers)
    temporary_path = None
    matches = 0
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            newline="",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as temporary:
            temporary_path = Path(temporary.name)
            writer = csv.writer(temporary)
            with path.open(mode="r", newline="", encoding="utf-8") as source:
                reader = csv.reader(source)
                header = next(reader, None)
                writer.writerow(header or headers)
                for row in reader:
                    if len(row) > key_column and row[key_column] == key_value:
                        matches += 1
                        writer.writerow(replacement if matches == 1 else row)
                    else:
                        writer.writerow(row)
        if matches != 1:
            reason = "not found" if matches == 0 else "not unique"
            raise ValueError(f"Row key {key_value!r} is {reason}.")
        os.replace(temporary_path, path)
    except Exception:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)
        raise
