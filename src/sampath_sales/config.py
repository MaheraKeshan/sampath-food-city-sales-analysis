"""File locations and CSV schemas used by the application."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

USER_HEADERS = ["Username", "Password", "Role"]
BRANCH_HEADERS = ["Branch ID", "Branch Name", "Location"]
PRODUCT_HEADERS = ["Product ID", "Product Name"]
SALE_HEADERS = ["Branch ID", "Product ID", "Amount Sold", "Date"]

DATA_DIR_ENV_VAR = "SAMPATH_DATA_DIR"
DEFAULT_DATA_DIR = "data"


@dataclass(frozen=True)
class DataPaths:
    """Locations of the four CSV files that make up the data store."""

    directory: Path

    @classmethod
    def from_environment(cls, override: str | os.PathLike | None = None) -> "DataPaths":
        """Build paths from an explicit directory, ``SAMPATH_DATA_DIR`` or ``./data``."""
        chosen = override or os.environ.get(DATA_DIR_ENV_VAR) or DEFAULT_DATA_DIR
        return cls(Path(chosen))

    @property
    def users(self) -> Path:
        return self.directory / "users.csv"

    @property
    def branches(self) -> Path:
        return self.directory / "branches.csv"

    @property
    def products(self) -> Path:
        return self.directory / "products.csv"

    @property
    def sales(self) -> Path:
        return self.directory / "sales.csv"
