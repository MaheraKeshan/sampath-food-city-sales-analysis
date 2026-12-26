"""CSV and SQLite implementations of the application's row-store interface."""

from __future__ import annotations

import shutil
import sqlite3
import tempfile
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, Iterator, Protocol, Sequence

from sampath_sales.config import (
    BRANCH_HEADERS,
    PRODUCT_HEADERS,
    SALE_HEADERS,
    USER_HEADERS,
    DataPaths,
)
from sampath_sales.data_loader import DataLoaderFactory
from sampath_sales.storage import append_rows, update_csv_row

_TABLE_HEADERS = {
    "users": USER_HEADERS,
    "branches": BRANCH_HEADERS,
    "products": PRODUCT_HEADERS,
    "sales": SALE_HEADERS,
}


def _quote(identifier: str) -> str:
    """Quote a SQL identifier from the fixed internal schema."""
    return '"' + identifier.replace('"', '""') + '"'


class RowStore(Protocol):
    """Common streaming/read and write surface consumed by commands."""

    backend: str

    def iter_rows(self, file_path: str | Path) -> Iterator[list[str]]: ...

    def append_rows(
        self, file_path: str | Path, rows: Iterable[Sequence], headers: Sequence[str]
    ) -> None: ...

    def create_user(
        self, file_path: str | Path, row: Sequence[str], headers: Sequence[str]
    ) -> None: ...

    def create_first_user(
        self, file_path: str | Path, row: Sequence[str], headers: Sequence[str]
    ) -> None: ...

    def update_row(
        self,
        file_path: str | Path,
        key_value: str,
        replacement: Sequence,
        headers: Sequence[str],
    ) -> None: ...

    def update_admin_sensitive(
        self, file_path: str | Path, key_value: str, replacement: Sequence,
        headers: Sequence[str], disabled_prefix: str,
    ) -> None: ...

    def close(self) -> None: ...


class CSVStore:
    """Thin row-store adapter over the existing CSV loader and storage helpers."""

    backend = "csv"
    _user_creation_lock = threading.RLock()

    def __init__(self, loader_factory: DataLoaderFactory | None = None):
        self.loader_factory = loader_factory or DataLoaderFactory()

    def iter_rows(self, file_path: str | Path) -> Iterator[list[str]]:
        return self.loader_factory.create_loader(file_path).iter_rows()

    def append_rows(
        self, file_path: str | Path, rows: Iterable[Sequence], headers: Sequence[str]
    ) -> None:
        append_rows(file_path, rows, headers)

    def create_user(
        self, file_path: str | Path, row: Sequence[str], headers: Sequence[str]
    ) -> None:
        if list(headers) != USER_HEADERS or len(row) != len(USER_HEADERS):
            raise ValueError("Unexpected columns for users table")
        username = str(row[0]).casefold()
        with self._user_creation_lock:
            if any(
                existing and existing[0].casefold() == username
                for existing in self.iter_rows(file_path)
            ):
                raise ValueError("That username is already registered.")
            append_rows(file_path, [row], USER_HEADERS)

    def create_first_user(
        self, file_path: str | Path, row: Sequence[str], headers: Sequence[str]
    ) -> None:
        if list(headers) != USER_HEADERS or len(row) != len(USER_HEADERS):
            raise ValueError("Unexpected columns for users table")
        with self._user_creation_lock:
            if any(self.iter_rows(file_path)):
                raise PermissionError("Initial administrator setup is available only on an empty user store.")
            append_rows(file_path, [row], USER_HEADERS)

    def update_row(
        self,
        file_path: str | Path,
        key_value: str,
        replacement: Sequence,
        headers: Sequence[str],
    ) -> None:
        update_csv_row(file_path, key_value, replacement, headers)

    def update_admin_sensitive(
        self, file_path: str | Path, key_value: str, replacement: Sequence,
        headers: Sequence[str], disabled_prefix: str,
    ) -> None:
        with self._user_creation_lock:
            users = list(self.iter_rows(file_path))
            matching = [row for row in users if row and row[0] == key_value]
            if len(matching) != 1:
                raise ValueError(f"User {key_value!r} is not uniquely defined.")
            current = matching[0]
            current_role = current[2].strip().lower() if len(current) >= 3 else "staff"
            current_enabled = len(current) >= 2 and not current[1].startswith(disabled_prefix)
            new_role = str(replacement[2]).strip().lower()
            new_enabled = not str(replacement[1]).startswith(disabled_prefix)
            if current_role == "admin" and current_enabled and (new_role != "admin" or not new_enabled):
                active_admins = sum(
                    1 for row in users if len(row) >= 3
                    and row[2].strip().lower() == "admin"
                    and not row[1].startswith(disabled_prefix)
                )
                if active_admins <= 1:
                    raise ValueError("The last active admin account cannot be disabled or demoted.")
            update_csv_row(file_path, key_value, replacement, headers)

    def close(self) -> None:
        """CSV files do not keep a persistent connection open."""


class SQLiteStore:
    """Persistent SQLite row store, optionally initialized from existing CSV files."""

    backend = "sqlite"

    def __init__(self, database_path: str | Path, seed_paths: DataPaths | None = None):
        self.database_path = Path(database_path).expanduser()
        if seed_paths is not None and self.database_path.resolve() in {
            path.resolve()
            for path in (seed_paths.users, seed_paths.branches, seed_paths.products, seed_paths.sales)
        }:
            raise ValueError("SQLite database path cannot be the same as a source CSV")
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(self.database_path)
        try:
            self._create_schema()
            if seed_paths is not None:
                self._seed_once(seed_paths)
        except Exception:
            self.connection.close()
            raise

    def _create_schema(self) -> None:
        with self.connection:
            for table, headers in _TABLE_HEADERS.items():
                columns = ", ".join(
                    f"{_quote(column)} TEXT NOT NULL"
                    + (" DEFAULT 'staff'" if table == "users" and column == "Role" else "")
                    for column in headers
                )
                self.connection.execute(
                    f"CREATE TABLE IF NOT EXISTS {_quote(table)} ({columns})"
                )
            self.connection.execute(
                "CREATE TABLE IF NOT EXISTS app_metadata "
                "(key TEXT PRIMARY KEY, value TEXT NOT NULL)"
            )

    def _table_for(self, file_path: str | Path) -> tuple[str, list[str]]:
        table = Path(file_path).stem
        headers = _TABLE_HEADERS.get(table)
        if headers is None:
            raise ValueError(f"Unsupported data table: {table!r}")
        return table, headers

    def _seed_once(self, paths: DataPaths) -> None:
        seeded = self.connection.execute(
            "SELECT value FROM app_metadata WHERE key = 'csv_seeded'"
        ).fetchone()
        if seeded:
            return
        has_data = any(
            self.connection.execute(f"SELECT 1 FROM {_quote(table)} LIMIT 1").fetchone()
            for table in _TABLE_HEADERS
        )
        with self.connection:
            if not has_data:
                csv_store = CSVStore()
                for table, headers in _TABLE_HEADERS.items():
                    source_path = getattr(paths, table)
                    source_rows = csv_store.iter_rows(source_path)
                    self.connection.executemany(
                        self._insert_statement(table, headers),
                        self._normalized_rows(table, source_rows, source_path),
                    )
            self.connection.execute(
                "INSERT OR REPLACE INTO app_metadata(key, value) VALUES('csv_seeded', '1')"
            )

    @staticmethod
    def _normalized_rows(
        table: str, rows: Iterable[Sequence[str]], source_path: Path
    ) -> Iterator[list[str]]:
        headers = _TABLE_HEADERS[table]
        for row_number, row in enumerate(rows, start=2):
            values = list(row)
            if table == "users" and len(values) == 2:
                values.append("staff")
            if len(values) != len(headers):
                raise ValueError(
                    f"Cannot import {source_path.name}:{row_number}; expected "
                    f"{len(headers)} columns, found {len(values)}. Fix the CSV or use CSV storage."
                )
            yield values

    @staticmethod
    def _insert_statement(table: str, headers: Sequence[str]) -> str:
        columns = ", ".join(_quote(column) for column in headers)
        placeholders = ", ".join("?" for _ in headers)
        return f"INSERT INTO {_quote(table)} ({columns}) VALUES ({placeholders})"

    def iter_rows(self, file_path: str | Path) -> Iterator[list[str]]:
        table, headers = self._table_for(file_path)
        columns = ", ".join(_quote(column) for column in headers)
        cursor = self.connection.execute(
            f"SELECT {columns} FROM {_quote(table)} ORDER BY rowid"
        )
        try:
            while batch := cursor.fetchmany(1000):
                for row in batch:
                    yield ["" if value is None else str(value) for value in row]
        finally:
            cursor.close()

    def append_rows(
        self, file_path: str | Path, rows: Iterable[Sequence], headers: Sequence[str]
    ) -> None:
        table, expected_headers = self._table_for(file_path)
        if list(headers) != expected_headers:
            raise ValueError(f"Unexpected columns for {table} table")
        with self.connection:
            self.connection.executemany(
                self._insert_statement(table, expected_headers),
                (tuple(str(value) for value in row) for row in rows),
            )

    def create_user(
        self, file_path: str | Path, row: Sequence[str], headers: Sequence[str]
    ) -> None:
        table, expected_headers = self._table_for(file_path)
        if table != "users" or list(headers) != USER_HEADERS or len(row) != len(USER_HEADERS):
            raise ValueError("Unexpected columns for users table")
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            existing = self.connection.execute(
                'SELECT 1 FROM "users" WHERE lower("Username") = lower(?) LIMIT 1',
                (str(row[0]),),
            ).fetchone()
            if existing:
                raise ValueError("That username is already registered.")
            self.connection.execute(
                self._insert_statement("users", USER_HEADERS),
                tuple(str(value) for value in row),
            )
            self.connection.commit()
        except Exception:
            self.connection.rollback()
            raise

    def create_first_user(
        self, file_path: str | Path, row: Sequence[str], headers: Sequence[str]
    ) -> None:
        table, expected_headers = self._table_for(file_path)
        if table != "users" or list(headers) != USER_HEADERS or len(row) != len(USER_HEADERS):
            raise ValueError("Unexpected columns for users table")
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            has_users = self.connection.execute('SELECT 1 FROM "users" LIMIT 1').fetchone()
            if has_users:
                raise PermissionError("Initial administrator setup is available only on an empty user store.")
            self.connection.execute(
                self._insert_statement("users", USER_HEADERS),
                tuple(str(value) for value in row),
            )
            self.connection.commit()
        except Exception:
            self.connection.rollback()
            raise

    def update_row(
        self,
        file_path: str | Path,
        key_value: str,
        replacement: Sequence,
        headers: Sequence[str],
    ) -> None:
        table, expected_headers = self._table_for(file_path)
        if list(headers) != expected_headers or len(replacement) != len(expected_headers):
            raise ValueError(f"Unexpected columns for {table} table")
        key_column = expected_headers[0]
        count = self.connection.execute(
            f"SELECT COUNT(*) FROM {_quote(table)} WHERE {_quote(key_column)} = ?",
            (key_value,),
        ).fetchone()[0]
        if count != 1:
            reason = "not found" if count == 0 else "not unique"
            raise ValueError(f"Row key {key_value!r} is {reason}.")
        assignments = ", ".join(
            f"{_quote(column)} = ?" for column in expected_headers
        )
        with self.connection:
            self.connection.execute(
                f"UPDATE {_quote(table)} SET {assignments} "
                f"WHERE {_quote(key_column)} = ?",
                tuple(str(value) for value in replacement) + (key_value,),
            )

    def import_csv_directory(self, csv_directory: str | Path) -> None:
        """Atomically replace all tables from a structurally validated CSV folder."""
        folder = Path(csv_directory).expanduser()
        csv_store = CSVStore()
        with self.connection:
            for table, headers in _TABLE_HEADERS.items():
                source_path = folder / f"{table}.csv"
                self.connection.execute(f'DELETE FROM "{table}"')
                self.connection.executemany(
                    self._insert_statement(table, headers),
                    self._normalized_rows(table, csv_store.iter_rows(source_path), source_path),
                )

    def restore_backup(self, backup_path: str | Path) -> None:
        """Replace this database from a validated SQLite backup file."""
        source_path = Path(backup_path).expanduser()
        if source_path.is_dir():
            source_path = source_path / self.database_path.name
        if not source_path.is_file() or source_path.resolve() == self.database_path.resolve():
            raise ValueError("Choose a separate SQLite backup file or its backup folder.")
        source = sqlite3.connect(source_path.resolve().as_uri() + "?mode=ro", uri=True)
        try:
            integrity = source.execute("PRAGMA quick_check").fetchone()
            if not integrity or integrity[0] != "ok":
                raise ValueError("The SQLite backup failed its integrity check.")
            for table, headers in _TABLE_HEADERS.items():
                columns = [row[1] for row in source.execute(f"PRAGMA table_info({_quote(table)})")]
                if columns != headers:
                    raise ValueError(f"The backup is missing the expected {table} table schema.")
            source.backup(self.connection)
        finally:
            source.close()

    def update_admin_sensitive(
        self, file_path: str | Path, key_value: str, replacement: Sequence,
        headers: Sequence[str], disabled_prefix: str,
    ) -> None:
        table, expected_headers = self._table_for(file_path)
        if table != "users" or list(headers) != USER_HEADERS or len(replacement) != len(USER_HEADERS):
            raise ValueError("Unexpected columns for users table")
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            rows = self.connection.execute(
                'SELECT "Password", "Role" FROM "users" WHERE "Username" = ?',
                (key_value,),
            ).fetchall()
            if len(rows) != 1:
                raise ValueError(f"User {key_value!r} is not uniquely defined.")
            current_password, current_role = rows[0]
            active_admin = (
                str(current_role).strip().lower() == "admin"
                and not str(current_password).startswith(disabled_prefix)
            )
            new_role = str(replacement[2]).strip().lower()
            new_enabled = not str(replacement[1]).startswith(disabled_prefix)
            if active_admin and (new_role != "admin" or not new_enabled):
                count = self.connection.execute(
                    'SELECT COUNT(*) FROM "users" WHERE lower("Role") = \'admin\' '
                    'AND "Password" NOT LIKE ?', (disabled_prefix + "%",)
                ).fetchone()[0]
                if count <= 1:
                    raise ValueError("The last active admin account cannot be disabled or demoted.")
            self.connection.execute(
                'UPDATE "users" SET "Username"=?, "Password"=?, "Role"=? WHERE "Username"=?',
                tuple(str(value) for value in replacement) + (key_value,),
            )
            self.connection.commit()
        except Exception:
            self.connection.rollback()
            raise

    def backup(self, backup_root: str | Path) -> Path:
        """Use SQLite's online backup API to create a timestamped database copy."""
        root = Path(backup_root).expanduser()
        root.mkdir(parents=True, exist_ok=True)
        backup_name = datetime.now(timezone.utc).strftime("backup-%Y%m%dT%H%M%S%fZ")
        destination = root / backup_name
        suffix = 1
        while destination.exists():
            destination = root / f"{backup_name}-{suffix}"
            suffix += 1

        temporary = Path(tempfile.mkdtemp(prefix=".backup-", dir=root))
        try:
            target = temporary / self.database_path.name
            with sqlite3.connect(target) as backup_connection:
                self.connection.backup(backup_connection)
            temporary.rename(destination)
        except Exception:
            shutil.rmtree(temporary, ignore_errors=True)
            raise
        return destination

    def close(self) -> None:
        self.connection.close()
