"""In-process application services shared by the desktop user interface.

This layer deliberately has no Qt dependency: widgets call these operations
rather than routing through the terminal-oriented command classes.
"""

from __future__ import annotations

import math
import re
from collections import deque
from datetime import date
from pathlib import Path
from typing import Iterable, Iterator

from sampath_sales import analysis
from sampath_sales.analysis import Sale
from sampath_sales.auth import VALID_ROLES, authenticate_user_rows, hash_password
from sampath_sales.config import (
    BRANCH_HEADERS,
    PRODUCT_HEADERS,
    SALE_HEADERS,
    USER_HEADERS,
    DataPaths,
)
from sampath_sales.maintenance import audit_data, create_backup
from sampath_sales.reporting import export_csv_report
from sampath_sales.stores import RowStore

_USERNAME_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{2,31}\Z")
MIN_PASSWORD_LENGTH = 12
MAX_PASSWORD_LENGTH = 128


class DesktopService:
    """Validate access and expose store/analysis operations to the GUI."""

    def __init__(self, paths: DataPaths, store: RowStore, today_fn=date.today):
        self.paths = paths
        self.store = store
        self.today_fn = today_fn

    def authenticate(self, username: str, password: str) -> str | None:
        """Return the authenticated role or ``None`` for invalid credentials."""
        return authenticate_user_rows(
            self.store.iter_rows(self.paths.users), username.strip().lower(), password
        )

    def create_user(
        self, actor_role: str, username: str, password: str, new_role: str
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
        return self._create_user(username, password, role)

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

    def dashboard_metrics(self) -> dict[str, float | int | str]:
        overall = analysis.total_summary(self.sales())
        weekly = analysis.weekly_summary(self.sales(), self.today_fn())
        return {
            "revenue": overall.total,
            "transactions": overall.transactions,
            "branches": len(self.rows(self.paths.branches)),
            "products": len(self.rows(self.paths.products)),
            "week_revenue": weekly.total,
            "week_start": weekly.week_start.isoformat(),
            "week_end": weekly.week_end.isoformat(),
        }

    def add_sale(self, role: str, branch_id: str, product_id: str, amount_text: str) -> None:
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

    def add_branch(self, role: str, branch_id: str, name: str, location: str) -> None:
        self._require_admin(role)
        values = [branch_id.strip(), name.strip(), location.strip()]
        if not all(values):
            raise ValueError("Branch ID, name, and location are required.")
        if any(row and row[0] == values[0] for row in self.store.iter_rows(self.paths.branches)):
            raise ValueError(f"Branch ID '{values[0]}' already exists.")
        self.store.append_rows(self.paths.branches, [values], BRANCH_HEADERS)

    def add_product(self, role: str, product_id: str, name: str) -> None:
        self._require_admin(role)
        values = [product_id.strip(), name.strip()]
        if not all(values):
            raise ValueError("Product ID and name are required.")
        if any(row and row[0] == values[0] for row in self.store.iter_rows(self.paths.products)):
            raise ValueError(f"Product ID '{values[0]}' already exists.")
        self.store.append_rows(self.paths.products, [values], PRODUCT_HEADERS)

    def rename_product(self, role: str, product_id: str, name: str) -> None:
        self._require_admin(role)
        product_id, name = product_id.strip(), name.strip()
        if not product_id or not name:
            raise ValueError("Select a product and enter its new name.")
        if not any(row and row[0] == product_id for row in self.store.iter_rows(self.paths.products)):
            raise ValueError(f"Unknown product ID '{product_id}'.")
        self.store.update_row(
            self.paths.products, product_id, [product_id, name], PRODUCT_HEADERS
        )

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

    def audit(self, role: str):
        self._require_admin(role)
        return audit_data(
            self.paths,
            row_reader=self.store.iter_rows,
            check_headers=self.store.backend == "csv",
        )

    def backup(self, role: str, backup_root: str | Path) -> Path:
        self._require_admin(role)
        if self.store.backend == "sqlite":
            backup = getattr(self.store, "backup", None)
            if backup is None:
                raise RuntimeError("The selected SQLite store does not support backups.")
            return backup(backup_root)
        return create_backup(self.paths, backup_root)

    @staticmethod
    def _require_admin(role: str) -> None:
        if role != "admin":
            raise PermissionError("This action is available to administrators only.")
