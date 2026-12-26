"""Command-line option tests for starting the desktop application."""

import pytest

from sampath_sales.desktop import parse_args


def test_desktop_launcher_defaults_to_csv_storage():
    args = parse_args([])
    assert args.storage == "csv"
    assert args.database is None


def test_desktop_launcher_accepts_sqlite_path():
    args = parse_args(["--storage", "sqlite", "--database", "custom.sqlite3"])
    assert args.storage == "sqlite"
    assert args.database == "custom.sqlite3"


def test_desktop_launcher_rejects_database_path_with_csv_storage():
    with pytest.raises(SystemExit):
        parse_args(["--database", "custom.sqlite3"])


def test_desktop_launcher_has_private_package_smoke_switch():
    args = parse_args(["--package-smoke-test"])
    assert args.package_smoke_test is True
