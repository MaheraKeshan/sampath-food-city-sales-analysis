"""Launch the optional PySide6 desktop application."""

from __future__ import annotations

import argparse
import sqlite3
import sys
from typing import Sequence

from sampath_sales.cli import initialise_data_files
from sampath_sales.config import DataPaths
from sampath_sales.desktop_service import DesktopService
from sampath_sales.stores import CSVStore, SQLiteStore


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="sampath-sales-desktop",
        description="Desktop sales analysis workspace for Sampath Food City.",
    )
    parser.add_argument(
        "--data-dir",
        help="folder holding users/branches/products/sales CSV files "
        "(default: $SAMPATH_DATA_DIR or ./data)",
    )
    parser.add_argument(
        "--storage",
        choices=("csv", "sqlite"),
        default="csv",
        help="storage backend (default: csv)",
    )
    parser.add_argument(
        "--database",
        help="SQLite database path (only with --storage sqlite)",
    )
    args = parser.parse_args(argv)
    if args.database and args.storage != "sqlite":
        parser.error("--database can only be used with --storage sqlite")
    return args


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        from PySide6.QtWidgets import QApplication, QMessageBox
    except ImportError:
        message = (
            "PySide6 or one of its Qt runtime libraries is missing or could not load. "
            "Install the desktop extra with `python -m pip install -e '.[gui]'` "
            "and verify your operating system's Qt runtime prerequisites."
        )
        if sys.stderr is not None:
            print(message, file=sys.stderr)
        return 2

    paths = DataPaths.from_environment(args.data_dir)
    store = None
    try:
        initialise_data_files(paths)
        if args.storage == "sqlite":
            database = args.database or str(paths.directory / "sampath_sales.sqlite3")
            store = SQLiteStore(database, seed_paths=paths)
        else:
            store = CSVStore()
        service = DesktopService(paths, store)
        if not any(store.iter_rows(paths.users)):
            app = QApplication.instance() or QApplication([])
            QMessageBox.critical(
                None,
                "No user accounts",
                f"No user accounts found in {paths.users}.\n\n"
                "Create sample data with: python scripts/generate_sample_data.py",
            )
            return 1
        from sampath_sales.desktop_ui import run_desktop

        return run_desktop(service)
    except (OSError, ValueError, sqlite3.Error) as error:
        message = f"Desktop application could not start: {error}"
        if sys.stderr is not None:
            print(message, file=sys.stderr)
        app = QApplication.instance() or QApplication([])
        QMessageBox.critical(None, "Startup error", message)
        return 1
    finally:
        if store is not None:
            store.close()


if __name__ == "__main__":
    raise SystemExit(main())
