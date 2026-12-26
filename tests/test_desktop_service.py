"""Tests for the Qt-independent application services used by the desktop GUI."""

from datetime import date

import pytest

from sampath_sales.auth import verify_password
from sampath_sales.desktop_service import DesktopService
from sampath_sales.stores import CSVStore, SQLiteStore


FIXED_DAY = date(2025, 1, 4)


@pytest.fixture
def service(paths):
    return DesktopService(paths, CSVStore(), today_fn=lambda: FIXED_DAY)


def test_desktop_service_authenticates_and_returns_role(service):
    assert service.authenticate("admin", "admin123") == "admin"
    assert service.authenticate("admin", "wrong") is None


def test_public_registration_creates_hashed_staff_account_only(service, paths):
    username = service.register_user("New.User", "Correct-Horse-56")
    row = next(row for row in service.rows(paths.users) if row[0] == username)
    assert username == "new.user"
    assert row[2] == "staff"
    assert row[1] != "Correct-Horse-56"
    assert verify_password("Correct-Horse-56", row[1])
    assert service.authenticate(username.upper(), "Correct-Horse-56") == "staff"


def test_registration_rejects_duplicate_names_case_insensitively(service):
    service.register_user("new.user", "Correct-Horse-56")
    with pytest.raises(ValueError, match="already registered"):
        service.register_user("NEW.USER", "Another-Password-99")


def test_registration_validates_username_and_password(service):
    with pytest.raises(ValueError, match="Username"):
        service.register_user("bad name", "Correct-Horse-56")
    with pytest.raises(ValueError, match="Password"):
        service.register_user("validname", "short")


def test_existing_admin_only_can_assign_privileged_roles(service):
    username = service.create_user_as_admin(
        "admin", "another.admin", "Correct-Horse-56", "admin"
    )
    assert service.authenticate(username, "Correct-Horse-56") == "admin"
    with pytest.raises(PermissionError):
        service.create_user_as_admin(
            "manager", "try.admin", "Correct-Horse-56", "admin"
        )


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
