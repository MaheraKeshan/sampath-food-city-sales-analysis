"""Interactive command-line interface: login and main menu."""

from __future__ import annotations

import argparse
import getpass
import sqlite3
import sys
from typing import Callable, Dict, List, Optional, Tuple

from sampath_sales import __version__
from sampath_sales.auth import (
    DEFAULT_ROLE,
    VALID_ROLES,
    authenticate_user_rows,
)
from sampath_sales.commands import (
    AddBranchCommand,
    AddProductCommand,
    AddSaleCommand,
    AllBranchesMonthlySalesAnalysisCommand,
    AppContext,
    Command,
    DataMaintenanceCommand,
    DetailedSalesReportsCommand,
    ExportReportCommand,
    MonthlySalesAnalysisCommand,
    PriceAnalysisCommand,
    TotalSalesAmountAnalysisCommand,
    UpdateProductCommand,
    WeeklySalesAnalysisCommand,
)
from sampath_sales.config import (
    BRANCH_HEADERS,
    PRODUCT_HEADERS,
    SALE_HEADERS,
    USER_HEADERS,
    DataPaths,
)
from sampath_sales.storage import ensure_csv
from sampath_sales.stores import CSVStore, SQLiteStore

MAX_LOGIN_ATTEMPTS = 3
LOGOUT_KEY = "13"

# Each entry: (menu label, builder that asks for any extra input and returns a Command)
MenuBuilder = Callable[[AppContext], Command]


def _date_bounds(ctx: AppContext) -> tuple[str, str]:
    start = ctx.ask("Enter start date YYYY-MM-DD (blank for no lower bound): ")
    end = ctx.ask("Enter end date YYYY-MM-DD (blank for no upper bound): ")
    return start, end


def _monthly_branch(ctx: AppContext) -> Command:
    branch_id = ctx.ask("Enter Branch ID: ")
    start, end = _date_bounds(ctx)
    return MonthlySalesAnalysisCommand(ctx, branch_id, start_date=start, end_date=end)


def _price(ctx: AppContext) -> Command:
    product_id = ctx.ask("Enter Product ID: ")
    start, end = _date_bounds(ctx)
    return PriceAnalysisCommand(ctx, product_id, start, end)


def _total_sales(ctx: AppContext) -> Command:
    start, end = _date_bounds(ctx)
    return TotalSalesAmountAnalysisCommand(ctx, start, end)


def _all_branches(ctx: AppContext) -> Command:
    start, end = _date_bounds(ctx)
    return AllBranchesMonthlySalesAnalysisCommand(
        ctx, start_date=start, end_date=end
    )


MENU: Dict[str, Tuple[str, MenuBuilder]] = {
    "1": ("Add a New Branch", AddBranchCommand),
    "2": ("Add a New Sale", AddSaleCommand),
    "3": ("Sales Analysis of a Specific Branch", _monthly_branch),
    "4": ("Product Sales Analysis", _price),
    "5": ("Weekly Sales Analysis of Supermarket Network", WeeklySalesAnalysisCommand),
    "6": ("Total Sales Analysis", _total_sales),
    "7": ("Sales Analysis of All Branches", _all_branches),
    "8": ("Export a Sales Report to CSV", ExportReportCommand),
    "9": ("Add a New Product", AddProductCommand),
    "10": ("Update a Product", UpdateProductCommand),
    "11": ("Detailed Sales Reports", DetailedSalesReportsCommand),
    "12": ("Data Audit and Backup", DataMaintenanceCommand),
}

ROLE_MENU_KEYS = {
    "admin": set(MENU),
    "manager": set(MENU) - {"1", "9", "10", "12"},
    "staff": set(MENU) - {"1", "2", "9", "10", "12"},
}


def menu_for_role(role: str) -> Dict[str, Tuple[str, MenuBuilder]]:
    """Return only menu actions allowed to the user's role."""
    if role not in VALID_ROLES:
        role = DEFAULT_ROLE
    allowed = ROLE_MENU_KEYS[role]
    return {key: item for key, item in MENU.items() if key in allowed}


def initialise_data_files(paths: DataPaths) -> None:
    """Create any missing CSV file with its header row."""
    ensure_csv(paths.users, USER_HEADERS)
    ensure_csv(paths.branches, BRANCH_HEADERS)
    ensure_csv(paths.products, PRODUCT_HEADERS)
    ensure_csv(paths.sales, SALE_HEADERS)


def login(ctx: AppContext, password_fn: Optional[Callable[[str], str]] = None) -> bool:
    """Prompt for credentials up to ``MAX_LOGIN_ATTEMPTS`` times (password input is hidden)."""
    password_fn = password_fn or getpass.getpass
    ctx.say("===== Login =====")
    for _ in range(MAX_LOGIN_ATTEMPTS):
        username = ctx.ask("Enter username: ")
        password = password_fn("Enter password: ")
        role = authenticate_user_rows(ctx.rows(ctx.paths.users), username, password)
        if role is not None:
            ctx.user_role = role
            ctx.say("Login successful!")
            ctx.say(f"Role: {role}")
            return True
        ctx.say("Invalid credentials. Please try again.")
    ctx.say("Too many failed attempts.")
    return False


def print_menu(ctx: AppContext) -> None:
    ctx.say(f"\n===== Main Menu ({ctx.user_role}) =====")
    for key, (label, _) in menu_for_role(ctx.user_role).items():
        ctx.say(f"{key}. {label}")
    ctx.say(f"{LOGOUT_KEY}. Log out")


def run_menu(ctx: AppContext) -> None:
    """Show only role-authorized actions until the user logs out."""
    while True:
        print_menu(ctx)
        choice = ctx.ask(f"Enter your choice (1-{LOGOUT_KEY}): ")
        if choice == LOGOUT_KEY:
            ctx.say("Logged out.")
            return
        visible_menu = menu_for_role(ctx.user_role)
        if choice not in MENU:
            ctx.say(f"Invalid choice. Please enter a number between 1 and {LOGOUT_KEY}.")
            continue
        if choice not in visible_menu:
            ctx.say("Access denied. Your role cannot use that option.")
            continue
        _, build = visible_menu[choice]
        build(ctx).execute()


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="sampath_sales",
        description="Sales data analysis system for Sampath Food City.",
    )
    parser.add_argument(
        "--data-dir",
        help="folder holding users/branches/products/sales CSV files "
        "(default: $SAMPATH_DATA_DIR or ./data)",
    )
    parser.add_argument(
        "--no-plots", action="store_true", help="print results only; do not open charts"
    )
    parser.add_argument(
        "--storage",
        choices=("csv", "sqlite"),
        default="csv",
        help="storage backend (default: csv)",
    )
    parser.add_argument(
        "--database",
        help="SQLite database path (default: <data-dir>/sampath_sales.sqlite3)",
    )
    parser.add_argument(
        "--setup-admin",
        action="store_true",
        help="create the first administrator on an empty user store before login",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    args = parser.parse_args(argv)
    if args.database and args.storage != "sqlite":
        parser.error("--database can only be used with --storage sqlite")
    return args


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    paths = DataPaths.from_environment(args.data_dir)
    store = None
    ctx = None
    try:
        # CSV files are also the one-time import source when SQLite is selected.
        initialise_data_files(paths)
        if args.storage == "sqlite":
            database_path = args.database or str(paths.directory / "sampath_sales.sqlite3")
            store = SQLiteStore(database_path, seed_paths=paths)
        else:
            store = CSVStore()
        ctx = AppContext(
            paths=paths,
            show_plots=not args.no_plots,
            store=store,
        )

        if args.setup_admin:
            from sampath_sales.desktop_service import DesktopService

            username = ctx.ask("First administrator username: ")
            password = getpass.getpass("First administrator password: ")
            confirm = getpass.getpass("Confirm password: ")
            if password != confirm:
                ctx.say("Passwords do not match.")
                return 1
            DesktopService(paths, store).bootstrap_admin(username, password)
            ctx.say("Initial administrator created.")
        if not any(ctx.rows(paths.users)):
            ctx.say(
                f"No user accounts found in {paths.users}.\n"
                "Create the first admin with: sampath-sales --setup-admin"
            )
            return 1

        try:
            if not login(ctx):
                return 1
            run_menu(ctx)
        except (EOFError, KeyboardInterrupt):
            ctx.say("\nGoodbye.")
        return 0
    except (OSError, ValueError, sqlite3.Error) as error:
        print(f"Storage initialization or operation failed: {error}")
        return 1
    finally:
        if store is not None:
            store.close()


if __name__ == "__main__":
    sys.exit(main())
