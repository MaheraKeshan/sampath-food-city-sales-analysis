"""Interactive command-line interface: login and main menu."""

from __future__ import annotations

import argparse
import getpass
import sys
from typing import Callable, Dict, List, Optional, Tuple

from sampath_sales import __version__
from sampath_sales.auth import authenticate, has_users
from sampath_sales.commands import (
    AddBranchCommand,
    AddSaleCommand,
    AllBranchesMonthlySalesAnalysisCommand,
    AppContext,
    Command,
    ExportReportCommand,
    MonthlySalesAnalysisCommand,
    PriceAnalysisCommand,
    TotalSalesAmountAnalysisCommand,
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

MAX_LOGIN_ATTEMPTS = 3
LOGOUT_KEY = "9"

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
}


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
        if authenticate(ctx.paths.users, username, password):
            ctx.say("Login successful!")
            return True
        ctx.say("Invalid credentials. Please try again.")
    ctx.say("Too many failed attempts.")
    return False


def print_menu(ctx: AppContext) -> None:
    ctx.say("\n===== Main Menu =====")
    for key, (label, _) in MENU.items():
        ctx.say(f"{key}. {label}")
    ctx.say(f"{LOGOUT_KEY}. Log out")


def run_menu(ctx: AppContext) -> None:
    """Show the menu until the user logs out."""
    while True:
        print_menu(ctx)
        choice = ctx.ask(f"Enter your choice (1-{LOGOUT_KEY}): ")
        if choice == LOGOUT_KEY:
            ctx.say("Logged out.")
            return
        if choice not in MENU:
            ctx.say(f"Invalid choice. Please enter a number between 1 and {LOGOUT_KEY}.")
            continue
        _, build = MENU[choice]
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
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    paths = DataPaths.from_environment(args.data_dir)
    initialise_data_files(paths)
    ctx = AppContext(paths=paths, show_plots=not args.no_plots)

    if not has_users(paths.users):
        ctx.say(
            f"No user accounts found in {paths.users}.\n"
            "Create the sample data first:  python scripts/generate_sample_data.py"
        )
        return 1

    try:
        if not login(ctx):
            return 1
        run_menu(ctx)
    except (EOFError, KeyboardInterrupt):
        ctx.say("\nGoodbye.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
