"""Data audits, metadata-only audit logging, and CSV backup/restore helpers."""

from __future__ import annotations

import csv
import json
import os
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
AUDIT_LOG_NAME = "audit.jsonl"


def record_audit_event(
    paths: DataPaths, action: str, actor: str, target: str = "", details: str = ""
) -> Path:
    """Append a metadata-only audit event; never include secrets or row contents."""
    if not action.strip() or not actor.strip():
        raise ValueError("Audit action and actor are required.")
    log_path = paths.directory / AUDIT_LOG_NAME
    log_path.parent.mkdir(parents=True, exist_ok=True)
    event = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "action": action.strip()[:80],
        "actor": actor.strip()[:128],
        "target": target.strip()[:128],
        "details": details.strip()[:500],
    }
    descriptor = os.open(log_path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    with os.fdopen(descriptor, "a", encoding="utf-8") as stream:
        stream.write(json.dumps(event, ensure_ascii=False) + "\n")
        stream.flush()
        os.fsync(stream.fileno())
    return log_path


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


def preview_csv_backup(backup_directory: str | Path) -> AuditReport:
    """Validate a CSV backup and return a bounded audit preview before restore."""
    source = Path(backup_directory).expanduser()
    expected = {
        "users.csv": (USER_HEADERS, USER_HEADERS[:2]),
        "branches.csv": (BRANCH_HEADERS,),
        "products.csv": (PRODUCT_HEADERS,),
        "sales.csv": (SALE_HEADERS,),
    }
    for name, headers in expected.items():
        path = source / name
        if not path.is_file() or path.is_symlink():
            raise ValueError(f"Backup is missing a regular {name} file.")
        try:
            with path.open("r", newline="", encoding="utf-8") as stream:
                actual = next(csv.reader(stream), None)
        except (OSError, csv.Error, UnicodeError) as error:
            raise ValueError(f"Cannot read {name}: {error}") from error
        if actual not in headers:
            raise ValueError(f"Invalid header in {name}; this is not a supported Sampath backup.")
    with tempfile.TemporaryDirectory(prefix="sampath-restore-preview-") as temporary:
        staging = DataPaths(Path(temporary))
        for name in expected:
            shutil.copyfile(source / name, staging.directory / name)
        report = audit_data(staging)
    structural = [
        issue for issue in report.issues
        if issue.message.startswith("expected ")
        or issue.message.startswith("could not read")
        or issue.message == "file is missing"
    ]
    if structural:
        sample = "; ".join(
            f"{item.file_name}:{item.row_number}: {item.message}"
            for item in structural[:5]
        )
        raise ValueError(f"Backup has invalid row structure: {sample}")
    return report


def restore_csv_backup(paths: DataPaths, backup_directory: str | Path) -> AuditReport:
    """Restore validated CSV files with rollback copies if replacement fails."""
    source = Path(backup_directory).expanduser()
    report = preview_csv_backup(source)
    filenames = ("users.csv", "branches.csv", "products.csv", "sales.csv")
    paths.directory.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=".restore-stage-", dir=paths.directory))
    rollback = Path(tempfile.mkdtemp(prefix=".restore-rollback-", dir=paths.directory))
    replaced: list[str] = []
    try:
        for name in filenames:
            shutil.copy2(source / name, stage / name)
            target = paths.directory / name
            if target.exists():
                shutil.copy2(target, rollback / name)
        for name in filenames:
            os.replace(stage / name, paths.directory / name)
            replaced.append(name)
    except Exception:
        for name in reversed(replaced):
            old = rollback / name
            target = paths.directory / name
            if old.exists():
                os.replace(old, target)
            else:
                target.unlink(missing_ok=True)
        raise
    finally:
        shutil.rmtree(stage, ignore_errors=True)
        shutil.rmtree(rollback, ignore_errors=True)
    return report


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
