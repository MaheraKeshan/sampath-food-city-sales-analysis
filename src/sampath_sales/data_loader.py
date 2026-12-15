"""Data loading: the Factory (and Singleton) pattern.

``DataLoaderFactory`` is a singleton that hands out the right ``DataLoader`` for a
file type. New formats are added by registering a loader class, so existing code
does not change (Open/Closed Principle).
"""

from __future__ import annotations

import csv
from abc import ABC, abstractmethod
from itertools import islice
from pathlib import Path
from typing import Iterator, List

Row = List[str]


class DataLoader(ABC):
    """Interface every data loader implements."""

    def __init__(self, file_path: str | Path):
        self.file_path = Path(file_path)

    @abstractmethod
    def iter_rows(self) -> Iterator[Row]:
        """Yield data rows one at a time (header excluded)."""

    def load_data(self) -> List[Row]:
        """Return every data row as a list. Use ``iter_rows`` for large files."""
        return list(self.iter_rows())

    def load_data_in_chunks(self, chunk_size: int = 10_000) -> Iterator[List[Row]]:
        """Yield lists of at most ``chunk_size`` rows, never holding the whole file."""
        if chunk_size < 1:
            raise ValueError("chunk_size must be at least 1")
        rows = self.iter_rows()
        while chunk := list(islice(rows, chunk_size)):
            yield chunk


class CSVDataLoader(DataLoader):
    """Reads rows from a CSV file with a header line. A missing file yields no rows."""

    def iter_rows(self) -> Iterator[Row]:
        if not self.file_path.exists():
            return
        with self.file_path.open(mode="r", newline="", encoding="utf-8") as file:
            reader = csv.reader(file)
            next(reader, None)  # skip the header; tolerates an empty file
            for row in reader:
                if row:  # ignore blank lines
                    yield row


class DataLoaderFactory:
    """Singleton factory that creates a loader based on the file extension."""

    _instance: "DataLoaderFactory | None" = None
    _registry: dict[str, type[DataLoader]] = {".csv": CSVDataLoader}

    def __new__(cls) -> "DataLoaderFactory":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    @classmethod
    def register(cls, extension: str, loader_class: type[DataLoader]) -> None:
        """Support a new file type without modifying existing code."""
        cls._registry[extension.lower()] = loader_class

    def create_loader(self, file_path: str | Path) -> DataLoader:
        path = Path(file_path)
        loader_class = self._registry.get(path.suffix.lower())
        if loader_class is None:
            raise ValueError(f"Unsupported file type: '{path.suffix}'")
        return loader_class(path)
