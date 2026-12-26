"""Tests for the interchangeable CSV and SQLite row stores."""

from __future__ import annotations

import sqlite3

import pytest

from sampath_sales.config import DataPaths, PRODUCT_HEADERS, SALE_HEADERS, USER_HEADERS
from sampath_sales.stores import CSVStore, SQLiteStore


def test_sqlite_store_imports_csv_data_and_normalizes_legacy_user_roles(paths, tmp_path):
    paths.users.write_text(
        "Username,Password\nlegacy,legacy-hash\n",
        encoding="utf-8",
    )
    database = tmp_path / "sales.sqlite3"
    store = SQLiteStore(database, seed_paths=paths)
    try:
        assert list(store.iter_rows(paths.users)) == [["legacy", "legacy-hash", "staff"]]
        assert list(store.iter_rows(paths.branches)) == [
            ["B001", "Main Branch", "Colombo"]
        ]
        assert list(store.iter_rows(paths.products)) == [
            ["P001", "Rice"],
            ["P002", "Sugar"],
        ]
        assert list(store.iter_rows(paths.sales)) == []
    finally:
        store.close()


def test_sqlite_store_appends_and_updates_records(paths, tmp_path):
    store = SQLiteStore(tmp_path / "empty.sqlite3")
    try:
        store.append_rows(paths.products, [["P010", "Tea"]], PRODUCT_HEADERS)
        store.update_row(
            paths.products,
            "P010",
            ["P010", "Green Tea"],
            PRODUCT_HEADERS,
        )
        store.append_rows(
            paths.sales,
            [["B001", "P010", "250.00", "2025-01-01"]],
            SALE_HEADERS,
        )

        assert list(store.iter_rows(paths.products)) == [["P010", "Green Tea"]]
        assert list(store.iter_rows(paths.sales)) == [
            ["B001", "P010", "250.00", "2025-01-01"]
        ]
        with pytest.raises(ValueError, match="not found"):
            store.update_row(
                paths.products,
                "missing",
                ["missing", "No product"],
                PRODUCT_HEADERS,
            )
    finally:
        store.close()


def test_sqlite_store_seeds_csv_only_once(paths, tmp_path):
    database = tmp_path / "persistent.sqlite3"
    first = SQLiteStore(database, seed_paths=paths)
    try:
        first.append_rows(paths.sales, [["B001", "P001", "99", "2025-01-01"]], SALE_HEADERS)
    finally:
        first.close()

    with paths.sales.open("a", encoding="utf-8") as csv_sales:
        csv_sales.write("B001,P001,555,2025-01-02\n")

    reopened = SQLiteStore(database, seed_paths=paths)
    try:
        assert list(reopened.iter_rows(paths.sales)) == [
            ["B001", "P001", "99", "2025-01-01"]
        ]
    finally:
        reopened.close()


def test_sqlite_backup_contains_a_readable_database(paths, tmp_path):
    store = SQLiteStore(tmp_path / "sales.sqlite3", seed_paths=paths)
    try:
        backup_directory = store.backup(tmp_path / "backups")
    finally:
        store.close()

    backup_database = backup_directory / "sales.sqlite3"
    with sqlite3.connect(backup_database) as connection:
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
    assert {"users", "branches", "products", "sales"} <= tables


def test_sqlite_database_must_not_overwrite_a_csv_source(paths):
    with pytest.raises(ValueError, match="cannot be the same as a source CSV"):
        SQLiteStore(paths.users, seed_paths=paths)


def test_csv_store_creates_unique_user_case_insensitively(paths):
    store = CSVStore()
    store.create_user(paths.users, ["new.user", "hash", "staff"], USER_HEADERS)
    assert any(row[0] == "new.user" for row in store.iter_rows(paths.users))
    with pytest.raises(ValueError, match="already registered"):
        store.create_user(paths.users, ["NEW.USER", "hash2", "admin"], USER_HEADERS)


def test_sqlite_store_creates_unique_user_case_insensitively(paths, tmp_path):
    store = SQLiteStore(tmp_path / "users.sqlite3", seed_paths=paths)
    try:
        store.create_user(paths.users, ["new.user", "hash", "staff"], USER_HEADERS)
        assert any(row[0] == "new.user" for row in store.iter_rows(paths.users))
        with pytest.raises(ValueError, match="already registered"):
            store.create_user(
                paths.users, ["NEW.USER", "hash2", "admin"], USER_HEADERS
            )
    finally:
        store.close()
