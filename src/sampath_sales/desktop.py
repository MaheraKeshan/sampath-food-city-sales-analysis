"""Launch the optional PySide6 desktop application."""

from __future__ import annotations

import argparse
import getpass
import os
import sqlite3
import sys
from pathlib import Path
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
    parser.add_argument("--database", help="SQLite database path (only with --storage sqlite)")
    parser.add_argument(
        "--setup-admin",
        action="store_true",
        help="create the first administrator on an empty data store, then launch",
    )
    parser.add_argument(
        "--package-smoke-test",
        action="store_true",
        help=argparse.SUPPRESS,
    )
    args = parser.parse_args(argv)
    if args.database and args.storage != "sqlite":
        parser.error("--database can only be used with --storage sqlite")
    return args


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    if args.package_smoke_test:
        try:
            from sampath_sales.desktop_ui import APP_STYLE  # noqa: F401
        except ImportError:
            return 2
        return 0
    data_override = args.data_dir
    if (
        data_override is None
        and not os.environ.get("SAMPATH_DATA_DIR")
        and getattr(sys, "frozen", False)
    ):
        local_app_data = os.environ.get("LOCALAPPDATA")
        if local_app_data:
            data_override = str(Path(local_app_data) / "Sampath Food City" / "Sales Desk")
    paths = DataPaths.from_environment(data_override)
    store = None
    app = None
    try:
        initialise_data_files(paths)
        if args.storage == "sqlite":
            database = args.database or str(paths.directory / "sampath_sales.sqlite3")
            store = SQLiteStore(database, seed_paths=paths)
        else:
            store = CSVStore()
        service = DesktopService(paths, store)
        if args.setup_admin and not getattr(sys, "frozen", False):
            username = input("First administrator username: ")
            password = getpass.getpass("First administrator password: ")
            confirm = getpass.getpass("Confirm password: ")
            if password != confirm:
                print("Passwords do not match.", file=sys.stderr)
                return 1
            service.bootstrap_admin(username, password)
            print("Initial administrator created. Starting the desktop application.")
        try:
            from PySide6.QtWidgets import QApplication, QMessageBox
        except ImportError:
            raise RuntimeError(
                "PySide6 or a Qt runtime library is missing. Install the desktop extra "
                "with `python -m pip install -e '.[gui]'` and verify Qt runtime prerequisites."
            ) from None
        app = QApplication.instance() or QApplication([])
        from sampath_sales.desktop_ui import APP_STYLE, run_desktop, run_first_admin_setup

        if not any(store.iter_rows(paths.users)):
            app.setStyle("Fusion")
            app.setStyleSheet(APP_STYLE)
            if not run_first_admin_setup(service):
                return 0
        return run_desktop(service)
    except (OSError, ValueError, PermissionError, RuntimeError, sqlite3.Error) as error:
        message = f"Desktop application could not start: {error}"
        print(message, file=sys.stderr)
        if app is not None:
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.critical(None, "Startup error", message)
        return 1
    finally:
        if store is not None:
            store.close()


if __name__ == "__main__":
    raise SystemExit(main())
