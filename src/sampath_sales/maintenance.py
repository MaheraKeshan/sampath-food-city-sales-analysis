"""Data quality audits and timestamped backups for the CSV store."""

from __future__ import annotations

import csv
import shutil
import tempfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Iterable, List, Sequence, Set

from sampath_sales.analysis import parse_sale
from sampath_sales.auth import DEFAULT_ROLE, VALID_ROLES
from sampath_sales.config import (
    BRANCH_HEADERS,
    PRODUCT_HEADERS,
    SALE_HEADERS,
    USER_HEADERS,
    DataPaths,
)
from sampath_sales.data_loader import DataLoaderFactory

MAX_AUDIT_DETAILS = 100


@dataclass(frozen=True)
class AuditIssue:
    file_name: str
    row_number: int
    message: str


@dataclass(frozen=True)
class AuditReport:
    rows_scanned: int
    issue_count: int
    issues: List[AuditIssue]
    details_truncated: bool


def audit_data(
    paths: DataPaths,
    max_details: int = MAX_AUDIT_DETAILS,
    row_reader: Callable[[Path], Iterable[Sequence[str]]] | None = None,
    check_headers: bool = True,
) -> AuditReport:
    """Check row shapes, duplicate IDs, sales values, and catalog references.

    Pass a store-backed ``row_reader`` for SQLite data. CSV headers are checked
    only when auditing the CSV backend.
    """
    if max_details < 0:
        raise ValueError("max_details must not be negative")

    issues: List[AuditIssue] = []
    issue_count = 0
    rows_scanned = 0

    def add_issue(file_path: Path, row_number: int, message: str) -> None:
        nonlocal issue_count
        issue_count += 1
        if len(issues) < max_details:
            issues.append(AuditIssue(file_path.name, row_number, message))

    def read_rows(file_path: Path) -> Iterable[Sequence[str]]:
        if row_reader is not None:
            return row_reader(file_path)
        return DataLoaderFactory().create_loader(file_path).iter_rows()

    def check_header(file_path: Path, accepted_headers: Sequence[Sequence[str]]) -> None:
        if not check_headers or not file_path.is_file():
            return
        try:
            with file_path.open(mode="r", newline="", encoding="utf-8") as source:
                actual = next(csv.reader(source), None)
        except (OSError, csv.Error) as error:
            add_issue(file_path, 1, f"could not read header: {error}")
            return
        if actual not in accepted_headers:
            expected = " or ".join(repr(list(header)) for header in accepted_headers)
            add_issue(
                file_path,
                1,
                f"invalid header {actual!r}; expected {expected}",
            )

    check_header(paths.users, (USER_HEADERS, USER_HEADERS[:2]))
    check_header(paths.branches, (BRANCH_HEADERS,))
    check_header(paths.products, (PRODUCT_HEADERS,))
    check_header(paths.sales, (SALE_HEADERS,))

    def load_catalog(file_path: Path, expected_columns: int, label: str) -> Set[str]:
        nonlocal rows_scanned
        identifiers: Set[str] = set()
        if not file_path.is_file():
            add_issue(file_path, 1, "file is missing")
            return identifiers

        for row_number, row in enumerate(read_rows(file_path), start=2):
            rows_scanned += 1
            if len(row) != expected_columns:
                add_issue(
                    file_path,
                    row_number,
                    f"expected {expected_columns} columns, found {len(row)}",
                )
            if not row or not row[0].strip():
                add_issue(file_path, row_number, f"{label} ID is blank")
                continue
            identifier = row[0].strip()
            if identifier in identifiers:
                add_issue(file_path, row_number, f"duplicate {label} ID {identifier!r}")
            identifiers.add(identifier)
            if len(row) > 1 and not row[1].strip():
                add_issue(file_path, row_number, f"{label} name is blank")
            if label == "Branch" and len(row) > 2 and not row[2].strip():
                add_issue(file_path, row_number, "Branch location is blank")
        return identifiers

    branches = load_catalog(paths.branches, 3, "Branch")
    products = load_catalog(paths.products, 2, "Product")

    if not paths.users.is_file():
        add_issue(paths.users, 1, "file is missing")
    else:
        seen_usernames: Set[str] = set()
        for row_number, row in enumerate(read_rows(paths.users), start=2):
            rows_scanned += 1
            if len(row) not in (2, 3):
                add_issue(paths.users, row_number, f"expected 2 or 3 columns, found {len(row)}")
            if not row or not row[0].strip():
                add_issue(paths.users, row_number, "username is blank")
                continue
            username = row[0].strip()
            if username in seen_usernames:
                add_issue(paths.users, row_number, f"duplicate username {username!r}")
            seen_usernames.add(username)
            if len(row) == 2:
                add_issue(
                    paths.users,
                    row_number,
                    f"legacy account has no role; it defaults to {DEFAULT_ROLE!r}",
                )
            elif len(row) >= 3 and row[2].strip().lower() not in VALID_ROLES:
                add_issue(paths.users, row_number, f"unknown role {row[2]!r}; defaults to {DEFAULT_ROLE!r}")

    if not paths.sales.is_file():
        add_issue(paths.sales, 1, "file is missing")
    else:
        for row_number, row in enumerate(read_rows(paths.sales), start=2):
            rows_scanned += 1
            if len(row) != 4:
                add_issue(paths.sales, row_number, f"expected 4 columns, found {len(row)}")
            try:
                sale = parse_sale(row)
            except ValueError as error:
                add_issue(paths.sales, row_number, str(error))
                continue
            if sale.branch_id not in branches:
                add_issue(paths.sales, row_number, f"unknown Branch ID {sale.branch_id!r}")
            if sale.product_id not in products:
                add_issue(paths.sales, row_number, f"unknown Product ID {sale.product_id!r}")

    return AuditReport(
        rows_scanned=rows_scanned,
        issue_count=issue_count,
        issues=issues,
        details_truncated=issue_count > len(issues),
    )


def create_backup(paths: DataPaths, backup_root: str | Path) -> Path:
    """Copy the four CSV data files into a new timestamped backup directory."""
    source_files = [paths.users, paths.branches, paths.products, paths.sales]
    missing = [path for path in source_files if not path.is_file()]
    if missing:
        names = ", ".join(path.name for path in missing)
        raise FileNotFoundError(f"Cannot back up; missing data files: {names}")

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
        for source in source_files:
            shutil.copy2(source, temporary / source.name)
        temporary.rename(destination)
    except Exception:
        shutil.rmtree(temporary, ignore_errors=True)
        raise
    return destination
