"""In-process application services shared by the desktop user interface.

This layer deliberately has no Qt dependency: widgets call these operations
rather than routing through the terminal-oriented command classes.
"""

from __future__ import annotations

import math
import re
import sqlite3
from collections import deque
from datetime import date, timedelta
from pathlib import Path
from typing import Iterable, Iterator

from sampath_sales import analysis
from sampath_sales.analysis import Sale
from sampath_sales.auth import (
    DISABLED_PASSWORD_PREFIX,
    VALID_ROLES,
    authenticate_user_rows,
    hash_password,
)
from sampath_sales.config import (
    BRANCH_HEADERS,
    PRODUCT_HEADERS,
    SALE_HEADERS,
    USER_HEADERS,
    DataPaths,
)
from sampath_sales.maintenance import (
    audit_data,
    create_backup,
    preview_csv_backup,
    record_audit_event,
    restore_csv_backup,
)
from sampath_sales.reporting import export_csv_report
from sampath_sales.stores import RowStore

_USERNAME_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{2,31}\Z")
MIN_PASSWORD_LENGTH = 12
MAX_PASSWORD_LENGTH = 128
_DISABLED_PASSWORD_PREFIX = DISABLED_PASSWORD_PREFIX


class DesktopService:
    """Validate access and expose store/analysis operations to the GUI."""

    def __init__(self, paths: DataPaths, store: RowStore, today_fn=date.today):
        self.paths = paths
        self.store = store
        self.today_fn = today_fn

    def authenticate(self, username: str, password: str) -> str | None:
        """Return the active authenticated role or ``None`` for invalid credentials."""
        rows = (
            row
            for row in self.store.iter_rows(self.paths.users)
            if len(row) < 2 or not row[1].startswith(_DISABLED_PASSWORD_PREFIX)
        )
        return authenticate_user_rows(rows, username.strip().lower(), password)

    def bootstrap_admin(self, username: str, password: str) -> str:
        """Provision the first administrator only while the user store is empty."""
        normalized = username.strip().lower()
        if not _USERNAME_PATTERN.fullmatch(normalized):
            raise ValueError("Username must be 3–32 characters and use letters, numbers, dots, underscores, or hyphens.")
        if not password.strip() or not MIN_PASSWORD_LENGTH <= len(password) <= MAX_PASSWORD_LENGTH:
            raise ValueError(f"Password must be {MIN_PASSWORD_LENGTH}–{MAX_PASSWORD_LENGTH} characters and cannot be blank.")
        self.store.create_first_user(
            self.paths.users,
            [normalized, hash_password(password), "admin"],
            USER_HEADERS,
        )
        record_audit_event(self.paths, "account.initial_admin_created", "local-setup", normalized)
        return normalized

    def create_user(
        self, actor_role: str, username: str, password: str, new_role: str,
        actor_username: str = "",
    ) -> str:
        """Create an account according to the existing user's provisioning rights."""
        role = new_role.strip().lower()
        if role not in VALID_ROLES:
            raise ValueError("Choose admin, manager, or staff for the new account.")
        allowed_roles = {
            "admin": VALID_ROLES,
            "manager": {"staff"},
        }.get(actor_role)
        if allowed_roles is None or role not in allowed_roles:
            raise PermissionError(
                f"A {actor_role} account cannot create a {role} account."
            )
        created = self._create_user(username, password, role)
        record_audit_event(
            self.paths, "account.created", actor_username or actor_role, created,
            f"role={role}",
        )
        return created

    def _create_user(self, username: str, password: str, role: str) -> str:
        normalized_username = username.strip().lower()
        if not _USERNAME_PATTERN.fullmatch(normalized_username):
            raise ValueError(
                "Username must be 3–32 characters: start with a letter or number, "
                "then use only letters, numbers, dots, underscores, or hyphens."
            )
        if (
            not password.strip()
            or len(password) < MIN_PASSWORD_LENGTH
            or len(password) > MAX_PASSWORD_LENGTH
        ):
            raise ValueError(
                f"Password must be {MIN_PASSWORD_LENGTH}–{MAX_PASSWORD_LENGTH} characters "
                "and cannot be blank."
            )
        password_hash = hash_password(password)
        self.store.create_user(
            self.paths.users,
            [normalized_username, password_hash, role],
            USER_HEADERS,
        )
        return normalized_username

    def change_password(
        self, username: str, current_password: str, new_password: str
    ) -> None:
        """Allow an active user to rotate their own password after verification."""
        row = self._find_user(username)
        if row[1].startswith(_DISABLED_PASSWORD_PREFIX) or not authenticate_user_rows(
            [row], row[0], current_password
        ):
            raise PermissionError("The current password is incorrect.")
        if len(new_password) < MIN_PASSWORD_LENGTH or len(new_password) > MAX_PASSWORD_LENGTH:
            raise ValueError(
                f"Password must be {MIN_PASSWORD_LENGTH}–{MAX_PASSWORD_LENGTH} characters."
            )
        if not new_password.strip():
            raise ValueError("Password cannot be blank.")
        if authenticate_user_rows([row], row[0], new_password):
            raise ValueError("Choose a password different from the current password.")
        role = row[2].strip().lower() if len(row) >= 3 else "staff"
        self.store.update_row(
            self.paths.users,
            row[0],
            [row[0], hash_password(new_password), role],
            USER_HEADERS,
        )
        record_audit_event(self.paths, "account.password_changed", row[0], row[0])

    def set_account_enabled(
        self, actor_role: str, actor_username: str, target_username: str, enabled: bool
    ) -> None:
        """Admins may disable accounts, but not themselves or the final active admin."""
        self._require_admin(actor_role)
        target = self._find_user(target_username)
        currently_enabled = not target[1].startswith(_DISABLED_PASSWORD_PREFIX)
        if currently_enabled == enabled:
            return
        target_role = target[2].strip().lower() if len(target) >= 3 else "staff"
        if target_role == "admin" and not enabled:
            active_admins = sum(
                1
                for row in self.store.iter_rows(self.paths.users)
                if len(row) >= 3
                and row[2].strip().lower() == "admin"
                and not row[1].startswith(_DISABLED_PASSWORD_PREFIX)
            )
            if active_admins <= 1:
                raise ValueError("The last active admin account cannot be disabled.")
        if target[0].casefold() == actor_username.casefold() and not enabled:
            raise ValueError("You cannot disable your own signed-in account.")
        stored_password = (
            target[1][len(_DISABLED_PASSWORD_PREFIX):]
            if enabled
            else _DISABLED_PASSWORD_PREFIX + target[1]
        )
        replacement = [target[0], stored_password, target_role]
        if target_role == "admin" and not enabled:
            self.store.update_admin_sensitive(
                self.paths.users, target[0], replacement, USER_HEADERS,
                _DISABLED_PASSWORD_PREFIX,
            )
        else:
            self.store.update_row(self.paths.users, target[0], replacement, USER_HEADERS)
        record_audit_event(
            self.paths,
            "account.enabled" if enabled else "account.disabled",
            actor_username,
            target[0],
        )

    def set_account_role(
        self, actor_role: str, actor_username: str, target_username: str, new_role: str
    ) -> None:
        """Admins may change roles but cannot remove the final active admin."""
        self._require_admin(actor_role)
        requested_role = new_role.strip().lower()
        if requested_role not in VALID_ROLES:
            raise ValueError("Choose admin, manager, or staff for the account.")
        target = self._find_user(target_username)
        current_role = target[2].strip().lower() if len(target) >= 3 else "staff"
        if current_role == requested_role:
            return
        active = not target[1].startswith(_DISABLED_PASSWORD_PREFIX)
        if (
            current_role == "admin"
            and requested_role != "admin"
            and active
            and sum(
                1 for row in self.store.iter_rows(self.paths.users)
                if len(row) >= 3 and row[2].strip().lower() == "admin"
                and not row[1].startswith(_DISABLED_PASSWORD_PREFIX)
            ) <= 1
        ):
            raise ValueError("The last active admin account cannot be demoted.")
        if target[0].casefold() == actor_username.casefold() and current_role == "admin" and requested_role != "admin":
            raise ValueError("You cannot demote your signed-in admin account.")
        replacement = [target[0], target[1], requested_role]
        if current_role == "admin" and active and requested_role != "admin":
            self.store.update_admin_sensitive(
                self.paths.users, target[0], replacement, USER_HEADERS,
                _DISABLED_PASSWORD_PREFIX,
            )
        else:
            self.store.update_row(self.paths.users, target[0], replacement, USER_HEADERS)
        record_audit_event(
            self.paths, "account.role_changed", actor_username, target[0],
            f"from={current_role};to={requested_role}",
        )

    def account_rows(self) -> list[list[str]]:
        """Return usernames, roles, and enabled/disabled status without password hashes."""
        result = []
        for row in self.store.iter_rows(self.paths.users):
            if not row:
                continue
            password_hash = row[1] if len(row) > 1 else ""
            role = row[2].strip().lower() if len(row) >= 3 else "staff"
            if role not in VALID_ROLES:
                role = "staff"
            result.append([
                row[0],
                role,
                "Disabled" if password_hash.startswith(_DISABLED_PASSWORD_PREFIX) else "Active",
            ])
        return result

    def _find_user(self, username: str) -> list[str]:
        matches = [
            row for row in self.store.iter_rows(self.paths.users)
            if row and row[0].casefold() == username.strip().casefold()
        ]
        if not matches:
            raise ValueError("User account not found.")
        if len(matches) != 1:
            raise ValueError("Username is not unique; fix the user data before proceeding.")
        if len(matches[0]) < 2:
            raise ValueError("User account data is incomplete.")
        return matches[0]

    def rows(self, file_path: str | Path) -> list[list[str]]:
        """Return a snapshot of rows from one of the configured data files."""
        return list(self.store.iter_rows(file_path))

    def sales(self) -> Iterator[Sale]:
        """Stream valid sales using the shared parser, skipping malformed rows."""
        return analysis.iter_sales(self.store.iter_rows(self.paths.sales))

    def recent_sales(self, limit: int = 5000) -> list[Sale]:
        """Return a bounded recent-sales snapshot for desktop tables."""
        if limit < 1:
            raise ValueError("limit must be at least one")
        return list(deque(self.sales(), maxlen=limit))

    def dashboard_metrics(
        self, start: date | None = None, end: date | None = None
    ) -> dict[str, float | int | str]:
        if start is not None and end is not None and end < start:
            raise ValueError("End date must be on or after start date.")
        overall = analysis.total_summary(self.sales(), start, end)
        weekly = analysis.weekly_summary(self.sales(), self.today_fn())
        comparison = analysis.total_summary(self.sales())
        change_percent = 0.0
        if start is not None and end is not None:
            days = (end - start).days + 1
            previous_end = start - timedelta(days=1)
            previous_start = previous_end - timedelta(days=days - 1)
            comparison = analysis.total_summary(self.sales(), previous_start, previous_end)
            if comparison.total:
                change_percent = (overall.total - comparison.total) * 100 / comparison.total
            elif overall.total:
                change_percent = 100.0
        return {
            "revenue": overall.total,
            "transactions": overall.transactions,
            "comparison_revenue": comparison.total,
            "comparison_transactions": comparison.transactions,
            "change_percent": change_percent,
            "branches": len(self.rows(self.paths.branches)),
            "products": len(self.rows(self.paths.products)),
            "week_revenue": weekly.total,
            "week_start": weekly.week_start.isoformat(),
            "week_end": weekly.week_end.isoformat(),
        }

    def add_sale(
        self, role: str, branch_id: str, product_id: str, amount_text: str,
        actor_username: str = "",
    ) -> None:
        if role not in {"admin", "manager"}:
            raise PermissionError("Your role cannot add sales.")
        branch_id, product_id = branch_id.strip(), product_id.strip()
        if not branch_id or not product_id:
            raise ValueError("Choose a branch and product.")
        if not any(row and row[0] == branch_id for row in self.store.iter_rows(self.paths.branches)):
            raise ValueError(f"Unknown branch ID '{branch_id}'.")
        if not any(row and row[0] == product_id for row in self.store.iter_rows(self.paths.products)):
            raise ValueError(f"Unknown product ID '{product_id}'.")
        try:
            amount = float(amount_text)
        except (TypeError, ValueError):
            raise ValueError("Amount must be a number greater than zero.") from None
        if not math.isfinite(amount) or amount <= 0:
            raise ValueError("Amount must be a finite number greater than zero.")
        self.store.append_rows(
            self.paths.sales,
            [[branch_id, product_id, amount_text.strip(), self.today_fn().isoformat()]],
            SALE_HEADERS,
        )
        record_audit_event(
            self.paths, "sales.sale_added", actor_username or role,
            f"{branch_id}/{product_id}", "sale recorded",
        )

    def add_branch(
        self, role: str, branch_id: str, name: str, location: str,
        actor_username: str = "",
    ) -> None:
        self._require_admin(role)
        values = [branch_id.strip(), name.strip(), location.strip()]
        if not all(values):
            raise ValueError("Branch ID, name, and location are required.")
        if any(row and row[0] == values[0] for row in self.store.iter_rows(self.paths.branches)):
            raise ValueError(f"Branch ID '{values[0]}' already exists.")
        self.store.append_rows(self.paths.branches, [values], BRANCH_HEADERS)
        record_audit_event(self.paths, "catalog.branch_added", actor_username or role, values[0])

    def add_product(
        self, role: str, product_id: str, name: str, actor_username: str = ""
    ) -> None:
        self._require_admin(role)
        values = [product_id.strip(), name.strip()]
        if not all(values):
            raise ValueError("Product ID and name are required.")
        if any(row and row[0] == values[0] for row in self.store.iter_rows(self.paths.products)):
            raise ValueError(f"Product ID '{values[0]}' already exists.")
        self.store.append_rows(self.paths.products, [values], PRODUCT_HEADERS)
        record_audit_event(self.paths, "catalog.product_added", actor_username or role, values[0])

    def rename_product(
        self, role: str, product_id: str, name: str, actor_username: str = ""
    ) -> None:
        self._require_admin(role)
        product_id, name = product_id.strip(), name.strip()
        if not product_id or not name:
            raise ValueError("Select a product and enter its new name.")
        if not any(row and row[0] == product_id for row in self.store.iter_rows(self.paths.products)):
            raise ValueError(f"Unknown product ID '{product_id}'.")
        self.store.update_row(
            self.paths.products, product_id, [product_id, name], PRODUCT_HEADERS
        )
        record_audit_event(self.paths, "catalog.product_renamed", actor_username or role, product_id)

    def report(self, report_type: str, start=None, end=None, branch_id: str | None = None):
        """Build a report result from shared analysis functions."""
        sales = self.sales()
        if report_type == "network_total":
            return analysis.total_summary(sales, start, end)
        if report_type == "branch_comparison":
            branch_ids = [row[0] for row in self.rows(self.paths.branches) if row]
            return analysis.branch_totals(sales, branch_ids, start_date=start, end_date=end)
        if report_type in {"daily_trend", "monthly_trend"}:
            granularity = "day" if report_type == "daily_trend" else "month"
            return analysis.sales_trend(sales, granularity, start, end)
        if report_type == "product_ranking":
            if not branch_id:
                raise ValueError("Choose a branch for the product ranking.")
            return analysis.branch_product_sales(sales, branch_id, start, end)
        raise ValueError(f"Unknown report type: {report_type}")

    def export_report(self, path: str | Path, headers: Iterable[str], rows: Iterable[Iterable]):
        return export_csv_report(path, list(headers), rows)

    def audit(self, role: str, actor_username: str = ""):
        self._require_admin(role)
        report = audit_data(
            self.paths,
            row_reader=self.store.iter_rows,
            check_headers=self.store.backend == "csv",
        )
        record_audit_event(
            self.paths, "maintenance.audit_run", actor_username or role,
            details=f"issues={report.issue_count};rows={report.rows_scanned}",
        )
        return report

    def backup(
        self, role: str, backup_root: str | Path, actor_username: str = ""
    ) -> Path:
        self._require_admin(role)
        if self.store.backend == "sqlite":
            backup = getattr(self.store, "backup", None)
            if backup is None:
                raise RuntimeError("The selected SQLite store does not support backups.")
            destination = backup(backup_root)
        else:
            destination = create_backup(self.paths, backup_root)
        record_audit_event(
            self.paths, "backup.created", actor_username or role, str(destination)
        )
        return destination

    def preview_restore(self, role: str, backup_path: str | Path):
        """Validate a selected backup and return an audit preview before overwrite."""
        self._require_admin(role)
        candidate = Path(backup_path).expanduser()
        is_csv_bundle = candidate.is_dir() and all(
            (candidate / f"{name}.csv").is_file()
            for name in ("users", "branches", "products", "sales")
        )
        if self.store.backend == "csv" or is_csv_bundle:
            return preview_csv_backup(backup_path)
        source_path = candidate
        if source_path.is_dir():
            source_path = source_path / getattr(self.store, "database_path").name
        if not source_path.is_file():
            raise ValueError("Select a valid SQLite backup file or its backup folder.")
        uri = source_path.resolve().as_uri() + "?mode=ro"
        source = sqlite3.connect(uri, uri=True)
        try:
            check = source.execute("PRAGMA quick_check").fetchone()
            if not check or check[0] != "ok":
                raise ValueError("The SQLite backup failed its integrity check.")
            expected = {
                "users": USER_HEADERS, "branches": BRANCH_HEADERS,
                "products": PRODUCT_HEADERS, "sales": SALE_HEADERS,
            }
            for table, headers in expected.items():
                actual = [row[1] for row in source.execute(f'PRAGMA table_info("{table}")')]
                if actual != headers:
                    raise ValueError(f"The backup is missing the expected {table} table schema.")

            def read_table(path):
                table = path.stem
                cursor = source.execute(f'SELECT * FROM "{table}" ORDER BY rowid')
                return (["" if value is None else str(value) for value in row] for row in cursor)

            return audit_data(self.paths, row_reader=read_table, check_headers=False)
        finally:
            source.close()

    def restore_backup(
        self, role: str, backup_path: str | Path, actor_username: str = ""
    ):
        """Restore only after the UI has presented the corresponding preview."""
        self._require_admin(role)
        report = self.preview_restore(role, backup_path)
        candidate = Path(backup_path).expanduser()
        is_csv_bundle = candidate.is_dir() and all(
            (candidate / f"{name}.csv").is_file()
            for name in ("users", "branches", "products", "sales")
        )
        if self.store.backend == "csv":
            restore_csv_backup(self.paths, backup_path)
        elif is_csv_bundle:
            import_csv = getattr(self.store, "import_csv_directory", None)
            if import_csv is None:
                raise RuntimeError("The selected SQLite store does not support CSV imports.")
            import_csv(backup_path)
        else:
            restore = getattr(self.store, "restore_backup", None)
            if restore is None:
                raise RuntimeError("The selected SQLite store does not support restore.")
            restore(backup_path)
        record_audit_event(
            self.paths,
            "data.csv_imported" if self.store.backend == "sqlite" and is_csv_bundle else "backup.restored",
            actor_username or role,
            str(backup_path),
            f"preview_issues={report.issue_count}",
        )
        return report

    @staticmethod
    def _require_admin(role: str) -> None:
        if role != "admin":
            raise PermissionError("This action is available to administrators only.")
