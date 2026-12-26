"""Tests for the Qt-independent application services used by the desktop GUI."""

from datetime import date

import pytest

from sampath_sales.desktop_service import DesktopService
from sampath_sales.maintenance import create_backup
from sampath_sales.stores import CSVStore, SQLiteStore


FIXED_DAY = date(2025, 1, 4)


@pytest.fixture
def service(paths):
    return DesktopService(paths, CSVStore(), today_fn=lambda: FIXED_DAY)


def test_desktop_service_authenticates_and_returns_role(service):
    assert service.authenticate("admin", "admin123") == "admin"
    assert service.authenticate("admin", "wrong") is None


def test_admin_can_create_staff_manager_and_admin_accounts(service):
    for role in ("staff", "manager", "admin"):
        username = service.create_user(
            "admin", f"new.{role}", "Correct-Horse-56", role
        )
        assert service.authenticate(username, "Correct-Horse-56") == role


def test_manager_can_create_staff_but_not_manager_or_admin(service):
    username = service.create_user(
        "manager", "managed.staff", "Correct-Horse-56", "staff"
    )
    assert service.authenticate(username, "Correct-Horse-56") == "staff"
    for role in ("manager", "admin"):
        with pytest.raises(PermissionError):
            service.create_user(
                "manager", f"denied.{role}", "Correct-Horse-56", role
            )


def test_staff_cannot_create_any_accounts(service):
    for role in ("staff", "manager", "admin"):
        with pytest.raises(PermissionError):
            service.create_user("staff", f"staff.{role}", "Correct-Horse-56", role)


def test_account_creation_validates_username_and_password(service):
    with pytest.raises(ValueError, match="Username"):
        service.create_user("admin", "bad name", "Correct-Horse-56", "staff")
    with pytest.raises(ValueError, match="Password"):
        service.create_user("manager", "validname", "short", "staff")


def test_bootstrap_admin_is_first_run_only_and_logged(paths):
    paths.users.write_text("Username,Password,Role" + chr(10), encoding="utf-8")
    service = DesktopService(paths, CSVStore())
    assert service.bootstrap_admin("owner", "Correct-Horse-56") == "owner"
    assert service.authenticate("owner", "Correct-Horse-56") == "admin"
    with pytest.raises(PermissionError, match="empty user store"):
        service.bootstrap_admin("another", "Correct-Horse-56")
    audit_lines = (paths.directory / "audit.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(audit_lines) == 1
    assert '"account.initial_admin_created"' in audit_lines[0]
    assert "Correct-Horse-56" not in audit_lines[0]


def test_user_can_change_password_and_admin_can_disable_enable_accounts(service):
    service.create_user("admin", "second.admin", "Correct-Horse-56", "admin")
    service.create_user("admin", "someone.staff", "Correct-Horse-56", "staff")
    service.change_password("someone.staff", "Correct-Horse-56", "Different-Horse-57")
    assert service.authenticate("someone.staff", "Correct-Horse-56") is None
    assert service.authenticate("someone.staff", "Different-Horse-57") == "staff"
    service.set_account_enabled("admin", "admin", "someone.staff", False)
    assert service.authenticate("someone.staff", "Different-Horse-57") is None
    service.set_account_enabled("admin", "admin", "someone.staff", True)
    assert service.authenticate("someone.staff", "Different-Horse-57") == "staff"


def test_last_active_admin_cannot_be_disabled_and_self_disable_is_blocked(service):
    with pytest.raises(ValueError, match="last active admin"):
        service.set_account_enabled("admin", "admin", "admin", False)
    service.create_user("admin", "second.admin", "Correct-Horse-56", "admin")
    with pytest.raises(ValueError, match="signed-in account"):
        service.set_account_enabled("admin", "admin", "admin", False)
    service.set_account_enabled("admin", "admin", "second.admin", False)
    with pytest.raises(ValueError, match="last active admin"):
        service.set_account_enabled("admin", "admin", "admin", False)


def test_last_active_admin_cannot_be_demoted(service):
    with pytest.raises(ValueError, match="last active admin"):
        service.set_account_role("admin", "admin", "admin", "staff")
    service.create_user("admin", "second.admin", "Correct-Horse-56", "admin")
    service.set_account_role("admin", "admin", "second.admin", "manager")
    assert service.authenticate("second.admin", "Correct-Horse-56") == "manager"


def test_password_change_requires_current_password_and_strong_new_value(service):
    with pytest.raises(PermissionError, match="current password"):
        service.change_password("admin", "wrong", "Different-Horse-57")
    with pytest.raises(ValueError, match="12"):
        service.change_password("admin", "admin123", "short")


def test_desktop_service_adds_sale_after_validation(service, paths):
    service.add_sale("manager", "B001", "P001", "123.50")
    assert list(CSVStore().iter_rows(paths.sales)) == [
        ["B001", "P001", "123.50", "2025-01-04"]
    ]


@pytest.mark.parametrize("amount", ["0", "-2", "nan", "inf", "nope"])
def test_desktop_service_rejects_invalid_sales(service, amount):
    with pytest.raises(ValueError):
        service.add_sale("manager", "B001", "P001", amount)


def test_desktop_service_enforces_catalog_and_maintenance_permissions(service):
    with pytest.raises(PermissionError):
        service.add_product("manager", "P010", "Tea")
    with pytest.raises(PermissionError):
        service.add_sale("staff", "B001", "P001", "100")
    with pytest.raises(PermissionError):
        service.audit("staff")
    with pytest.raises(PermissionError):
        service.backup("manager", "unused")


def test_desktop_service_adds_and_renames_catalog_items(service, paths):
    service.add_branch("admin", "B002", "North", "Jaffna")
    service.add_product("admin", "P010", "Tea")
    service.rename_product("admin", "P010", "Ceylon Tea")
    assert [row[0] for row in service.rows(paths.branches)] == ["B001", "B002"]
    assert service.rows(paths.products)[-1] == ["P010", "Ceylon Tea"]


def test_dashboard_metrics_stream_full_sales_and_report_recent_snapshot(service, add_sales):
    add_sales([
        ["B001", "P001", "100", "2024-12-31"],
        ["B001", "P002", "250", "2025-01-02"],
    ])
    metrics = service.dashboard_metrics()
    assert metrics["revenue"] == 350
    assert metrics["transactions"] == 2
    assert [sale.amount for sale in service.recent_sales(1)] == [250]
    with pytest.raises(ValueError, match="at least one"):
        service.recent_sales(0)


def test_dashboard_metrics_compare_matching_previous_period(service, add_sales):
    add_sales([
        ["B001", "P001", "100", "2024-12-01"],
        ["B001", "P001", "150", "2024-12-02"],
        ["B001", "P001", "300", "2024-12-03"],
    ])
    metrics = service.dashboard_metrics(date(2024, 12, 3), date(2024, 12, 3))
    assert metrics["revenue"] == 300
    assert metrics["comparison_revenue"] == 150
    assert metrics["change_percent"] == 100
    with pytest.raises(ValueError, match="End date"):
        service.dashboard_metrics(date(2024, 12, 4), date(2024, 12, 3))


def test_desktop_service_reports_use_existing_analysis_and_date_filters(service, add_sales):
    add_sales([
        ["B001", "P001", "100", "2024-12-31"],
        ["B001", "P002", "250", "2025-01-02"],
    ])
    report = service.report("network_total", date(2025, 1, 1), date(2025, 1, 31))
    assert report.transactions == 1
    assert report.total == 250
    ranking = service.report("product_ranking", branch_id="B001")
    assert ranking[0].product_id == "P002"


def test_sqlite_backup_preview_and_restore(paths, tmp_path):
    store = SQLiteStore(tmp_path / "live.sqlite3", seed_paths=paths)
    service = DesktopService(paths, store)
    try:
        backup = service.backup("admin", tmp_path / "backups", "admin")
        service.add_sale("manager", "B001", "P001", "85")
        report = service.preview_restore("admin", backup)
        assert report.issue_count == 0
        service.restore_backup("admin", backup, "admin")
        assert len(list(store.iter_rows(paths.sales))) == 0
    finally:
        store.close()


def test_sqlite_import_from_validated_csv_bundle(paths, tmp_path):
    store = SQLiteStore(tmp_path / "import.sqlite3", seed_paths=paths)
    service = DesktopService(paths, store)
    try:
        csv_bundle = create_backup(paths, tmp_path / "csv-backups")
        service.add_sale("manager", "B001", "P001", "85")
        report = service.preview_restore("admin", csv_bundle)
        assert report.issue_count == 0
        service.restore_backup("admin", csv_bundle, "admin")
        assert len(list(store.iter_rows(paths.sales))) == len(list(CSVStore().iter_rows(paths.sales)))
    finally:
        store.close()


def test_sqlite_guarded_admin_disable_and_demotion(paths, tmp_path):
    store = SQLiteStore(tmp_path / "guard.sqlite3", seed_paths=paths)
    service = DesktopService(paths, store)
    try:
        service.create_user("admin", "backup.admin", "Correct-Horse-56", "admin")
        service.set_account_enabled("admin", "admin", "backup.admin", False)
        with pytest.raises(ValueError, match="last active admin"):
            service.set_account_role("admin", "admin", "admin", "staff")
        service.set_account_enabled("admin", "admin", "backup.admin", True)
        service.set_account_role("admin", "admin", "backup.admin", "manager")
        assert service.authenticate("backup.admin", "Correct-Horse-56") == "manager"
    finally:
        store.close()


def test_desktop_service_persists_through_selected_sqlite_store(paths, tmp_path):
    store = SQLiteStore(tmp_path / "desktop.sqlite3", seed_paths=paths)
    service = DesktopService(paths, store, today_fn=lambda: FIXED_DAY)
    try:
        assert service.authenticate("admin", "admin123") == "admin"
        service.add_sale("manager", "B001", "P001", "85")
        assert list(store.iter_rows(paths.sales)) == [
            ["B001", "P001", "85", "2025-01-04"]
        ]
    finally:
        store.close()
