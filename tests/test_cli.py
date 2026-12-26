"""Login, menu and end-to-end tests (TC numbers refer to the original test plan)."""

from __future__ import annotations

import pytest

from sampath_sales import cli
from sampath_sales.auth import (
    authenticate,
    authenticate_user,
    hash_password,
    verify_password,
)
from sampath_sales.commands import AppContext
from sampath_sales.config import USER_HEADERS, DataPaths
from sampath_sales.data_loader import CSVDataLoader

from conftest import write_csv


def make_login_context(paths, usernames):
    outputs = []
    names = iter(usernames)
    ctx = AppContext(
        paths=paths,
        show_plots=False,
        input_fn=lambda prompt: next(names),
        output_fn=outputs.append,
    )
    return ctx, outputs


# ------------------------------------------------------------------- A. login


def test_tc2_valid_login(paths):
    ctx, out = make_login_context(paths, ["admin"])
    assert cli.login(ctx, password_fn=lambda prompt: "admin123") is True
    assert ctx.user_role == "admin"
    assert "Role: admin" in out
    assert "Login successful!" in out


def test_tc1_invalid_login_prompts_retry_then_succeeds(paths):
    ctx, out = make_login_context(paths, ["admin", "admin"])
    passwords = iter(["wrong", "admin123"])
    assert cli.login(ctx, password_fn=lambda prompt: next(passwords)) is True
    assert out.count("Invalid credentials. Please try again.") == 1


def test_login_locks_out_after_three_failures(paths):
    ctx, out = make_login_context(paths, ["admin"] * 3)
    assert cli.login(ctx, password_fn=lambda prompt: "nope") is False
    assert "Too many failed attempts." in out


def test_header_row_is_not_a_valid_login(paths):
    """Regression: the old code accepted the CSV header ('Username'/'Password')."""
    assert authenticate(paths.users, "Username", "Password") is False


def test_unknown_user_is_rejected(paths):
    assert authenticate(paths.users, "ghost", "admin123") is False


def test_authentication_returns_role_and_legacy_accounts_default_to_staff(
    paths, tmp_path
):
    assert authenticate_user(paths.users, "admin", "admin123") == "admin"

    legacy_users = tmp_path / "legacy-users.csv"
    write_csv(
        legacy_users,
        ["Username", "Password"],
        [["legacy", hash_password("legacy-password", iterations=1000)]],
    )
    assert authenticate_user(legacy_users, "legacy", "legacy-password") == "staff"


def test_unknown_role_is_restricted_to_staff(paths, tmp_path):
    users_file = tmp_path / "unknown-role.csv"
    write_csv(
        users_file,
        USER_HEADERS,
        [["user", hash_password("pw", iterations=1000), "superuser"]],
    )
    assert authenticate_user(users_file, "user", "pw") == "staff"


def test_disabled_password_marker_is_rejected_by_authentication():
    stored = "disabled$" + hash_password("Correct-Horse-56", iterations=1000)
    assert verify_password("Correct-Horse-56", stored) is False
    from sampath_sales.auth import authenticate_user_rows
    assert authenticate_user_rows(
        [["disabled.user", stored, "admin"]], "disabled.user", "Correct-Horse-56"
    ) is None


def test_password_hashing_round_trip():
    stored = hash_password("s3cret")
    assert "s3cret" not in stored
    assert verify_password("s3cret", stored)
    assert not verify_password("S3cret", stored)


def test_hashes_are_salted():
    assert hash_password("same", iterations=1000) != hash_password("same", iterations=1000)


def test_malformed_stored_hash_never_matches():
    bad_hashes = [
        "",
        "plaintext",
        "a$b$c",
        "pbkdf2_sha256$x$y$z",
        "md5$1$AA==$AA==",
        "pbkdf2_sha256$0$YQ==$YQ==",
        "pbkdf2_sha256$-1$YQ==$YQ==",
        "pbkdf2_sha256$not-an-int$YQ==$YQ==",
        "pbkdf2_sha256$1000001$YQ==$YQ==",
    ]
    for bad in bad_hashes:
        assert verify_password("anything", bad) is False


def test_excessive_iterations_are_rejected_before_pbkdf2(monkeypatch):
    calls = []

    def record_pbkdf2(*args, **kwargs):
        calls.append((args, kwargs))
        return b""

    monkeypatch.setattr("sampath_sales.auth.hashlib.pbkdf2_hmac", record_pbkdf2)
    assert verify_password("anything", "pbkdf2_sha256$1000001$YQ==$YQ==") is False
    assert calls == []


@pytest.mark.parametrize("iterations", [0, -1, 1_000_001])
def test_hash_password_rejects_iterations_outside_policy(iterations):
    with pytest.raises(ValueError):
        hash_password("secret", iterations=iterations)


# --------------------------------------------------------------------- menu


def test_tc11_menu_lists_all_options(make_session):
    session = make_session(["13"])
    cli.run_menu(session.context)

    for number in range(1, 13):
        assert any(line.startswith(f"{number}. ") for line in session.output)
    assert any(line.startswith("11. Detailed Sales Reports") for line in session.output)
    assert any(line.startswith("12. Data Audit and Backup") for line in session.output)
    assert any(line.startswith("13. Log out") for line in session.output)


def test_logout_option_ends_menu_cleanly(make_session):
    """Logout remains available after adding menu actions."""
    session = make_session(["13"])
    cli.run_menu(session.context)
    assert "Logged out." in session.output


def test_invalid_menu_choice_is_reported_and_menu_continues(make_session):
    session = make_session(["99", "", "x", "13"])
    cli.run_menu(session.context)
    assert session.text.count("Invalid choice") == 3


def test_role_menus_and_staff_write_access_are_restricted(make_session, paths):
    assert set(cli.menu_for_role("admin")) == set(cli.MENU)
    assert "1" not in cli.menu_for_role("manager")
    assert "2" in cli.menu_for_role("manager")
    assert "1" not in cli.menu_for_role("staff")
    assert "2" not in cli.menu_for_role("staff")
    assert "8" in cli.menu_for_role("staff")  # report export is read-only to source data
    assert "9" not in cli.menu_for_role("manager")
    assert "10" not in cli.menu_for_role("manager")
    assert "11" in cli.menu_for_role("manager")
    assert "12" not in cli.menu_for_role("manager")
    assert "9" not in cli.menu_for_role("staff")
    assert "10" not in cli.menu_for_role("staff")
    assert "11" in cli.menu_for_role("staff")
    assert "12" not in cli.menu_for_role("staff")

    branches_before = paths.branches.read_text(encoding="utf-8")
    products_before = paths.products.read_text(encoding="utf-8")
    session = make_session(["1", "9", "10", "12", "13"])
    session.context.user_role = "staff"
    cli.run_menu(session.context)

    assert session.text.count("Access denied. Your role cannot use that option.") == 4
    assert "1. Add a New Branch" not in session.output
    assert "9. Add a New Product" not in session.output
    assert "10. Update a Product" not in session.output
    assert "12. Data Audit and Backup" not in session.output
    assert paths.branches.read_text(encoding="utf-8") == branches_before
    assert paths.products.read_text(encoding="utf-8") == products_before


def test_menu_drives_branch_product_and_sale_creation(make_session, paths):
    session = make_session(
        [
            "1", "B002", "Second", "Kandy",
            "9", "P006", "Yogurt",
            "10", "P006", "Fresh Yogurt",
            "2", "B002", "P006", "500",
            "13",
        ]
    )
    cli.run_menu(session.context)

    assert any("Branch Second added successfully." in line for line in session.output)
    assert any("Product Yogurt added successfully." in line for line in session.output)
    assert any("Product P006 updated to Fresh Yogurt." in line for line in session.output)
    assert any("Sale added successfully." in line for line in session.output)
    assert CSVDataLoader(paths.products).load_data()[-1] == ["P006", "Fresh Yogurt"]


def test_menu_runs_parameterised_analysis(make_session, add_sales):
    add_sales([["B001", "P001", "100", "2024-12-01"], ["B001", "P001", "300", "2024-12-02"]])
    session = make_session(
        [
            "3", "B001", "2024-12-01", "2024-12-02",
            "4", "P001", "2024-12-01", "2024-12-02",
            "6", "2024-12-01", "2024-12-02", "13",
        ]
    )
    cli.run_menu(session.context)

    assert "Total Sales: 400.00 LKR" in session.output
    assert "Median Price: 200.00 LKR" in session.output
    assert "Total Sales Amount: 400.00 LKR" in session.output


# --------------------------------------------------------------- entry point


def test_main_creates_missing_files_and_explains_when_no_users(tmp_path, capsys):
    exit_code = cli.main(["--data-dir", str(tmp_path / "fresh"), "--no-plots"])

    assert exit_code == 1
    output = capsys.readouterr().out
    assert "sampath-sales --setup-admin" in output
    for name in ("users", "branches", "products", "sales"):
        assert (tmp_path / "fresh" / f"{name}.csv").exists()


def test_main_end_to_end(tmp_path, monkeypatch, capsys):
    paths = DataPaths(tmp_path)
    cli.initialise_data_files(paths)
    write_csv(
        paths.users,
        USER_HEADERS,
        [["admin", hash_password("pw", iterations=1000), "admin"]],
    )
    inputs = iter(["admin", "6", "", "", "13"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(inputs))
    monkeypatch.setattr(cli.getpass, "getpass", lambda prompt="": "pw")

    assert cli.main(["--data-dir", str(tmp_path), "--no-plots"]) == 0
    output = capsys.readouterr().out
    assert "Login successful!" in output
    assert "Total Sales Amount: 0.00 LKR" in output
    assert "Logged out." in output


def test_main_sqlite_backend_persists_sales_across_sessions(
    tmp_path, monkeypatch, capsys
):
    paths = DataPaths(tmp_path / "csv-data")
    cli.initialise_data_files(paths)
    write_csv(paths.users, USER_HEADERS, [["admin", hash_password("pw", iterations=1000), "admin"]])
    write_csv(paths.branches, ["Branch ID", "Branch Name", "Location"], [["B001", "Main", "Colombo"]])
    write_csv(paths.products, ["Product ID", "Product Name"], [["P001", "Rice"]])
    database = tmp_path / "store.sqlite3"
    argv = [
        "--data-dir", str(paths.directory),
        "--storage", "sqlite",
        "--database", str(database),
        "--no-plots",
    ]

    def run_session(inputs):
        answers = iter(inputs)
        monkeypatch.setattr("builtins.input", lambda prompt="": next(answers))
        monkeypatch.setattr(cli.getpass, "getpass", lambda prompt="": "pw")
        return cli.main(argv)

    assert run_session(["admin", "2", "B001", "P001", "125.50", "13"]) == 0
    first_output = capsys.readouterr().out
    assert "Sale added successfully." in first_output

    assert run_session(["admin", "6", "", "", "13"]) == 0
    second_output = capsys.readouterr().out
    assert "Total Sales Amount: 125.50 LKR" in second_output
    assert database.exists()
    assert CSVDataLoader(paths.sales).load_data() == []


def test_main_exits_cleanly_on_end_of_input(tmp_path, monkeypatch, capsys):
    paths = DataPaths(tmp_path)
    cli.initialise_data_files(paths)
    write_csv(
        paths.users,
        USER_HEADERS,
        [["admin", hash_password("pw", iterations=1000), "admin"]],
    )

    def raise_eof(prompt=""):
        raise EOFError

    monkeypatch.setattr("builtins.input", raise_eof)
    assert cli.main(["--data-dir", str(tmp_path), "--no-plots"]) == 0
    assert "Goodbye." in capsys.readouterr().out
