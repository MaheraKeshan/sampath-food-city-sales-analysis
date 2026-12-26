"""Menu actions: the Command pattern.

Each action is a small class with one ``execute()`` method. Commands receive an
``AppContext`` (file locations, input/output functions, plotting switch) instead of
using globals, which keeps them easy to test and to extend (Dependency Inversion).
"""

from __future__ import annotations

import math
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date
from typing import Callable, Iterator, List, Optional

from sampath_sales import analysis, plots
from sampath_sales.config import (
    BRANCH_HEADERS,
    PRODUCT_HEADERS,
    SALE_HEADERS,
    DataPaths,
)
from sampath_sales.maintenance import audit_data, create_backup
from sampath_sales.reporting import export_csv_report
from sampath_sales.stores import CSVStore, RowStore


@dataclass
class AppContext:
    """Everything a command needs from the outside world."""

    paths: DataPaths
    show_plots: bool = True
    input_fn: Callable[[str], str] = lambda prompt: input(prompt)
    output_fn: Callable[..., None] = lambda message: print(message)
    today_fn: Callable[[], date] = date.today
    store: RowStore = field(default_factory=CSVStore)
    user_role: str = "staff"

    def ask(self, prompt: str) -> str:
        return self.input_fn(prompt).strip()

    def say(self, message: str = "") -> None:
        self.output_fn(message)

    def rows(self, file_path) -> Iterator[List[str]]:
        return self.store.iter_rows(file_path)

    def append_rows(self, file_path, rows, headers) -> None:
        self.store.append_rows(file_path, rows, headers)

    def update_row(self, file_path, key_value, replacement, headers) -> None:
        self.store.update_row(file_path, key_value, replacement, headers)

    def sales(self) -> Iterator[analysis.Sale]:
        return analysis.iter_sales(self.rows(self.paths.sales))


def format_lkr(value: float) -> str:
    return f"{value:,.2f} LKR"


def _period_label(month=None, start_date=None, end_date=None) -> str:
    if month:
        return month
    if start_date or end_date:
        start = start_date.isoformat() if start_date else "beginning"
        end = end_date.isoformat() if end_date else "present"
        return f"{start} to {end}"
    return "all dates"


class Command(ABC):
    """Interface for every menu action."""

    def __init__(self, context: AppContext):
        self.context = context

    @abstractmethod
    def execute(self) -> None:
        """Run the action."""


# ----------------------------------------------------------------- data entry


class AddBranchCommand(Command):
    def execute(self) -> None:
        ctx = self.context
        ctx.say("\n===== Add New Branch =====")
        branch_id = ctx.ask("Enter Branch ID: ")
        branch_name = ctx.ask("Enter Branch Name: ")
        location = ctx.ask("Enter Location: ")

        if not (branch_id and branch_name and location):
            ctx.say("Branch ID, name and location are all required. Nothing was saved.")
            return
        if any(row[0] == branch_id for row in ctx.rows(ctx.paths.branches)):
            ctx.say(f"Branch ID {branch_id} already exists. Nothing was saved.")
            return

        ctx.append_rows(
            ctx.paths.branches, [[branch_id, branch_name, location]], BRANCH_HEADERS
        )
        ctx.say(f"Branch {branch_name} added successfully.")


class AddProductCommand(Command):
    def execute(self) -> None:
        ctx = self.context
        ctx.say("\n===== Add New Product =====")
        product_id = ctx.ask("Enter Product ID: ")
        product_name = ctx.ask("Enter Product Name: ")

        if not (product_id and product_name):
            ctx.say("Product ID and name are required. Nothing was saved.")
            return
        if any(row[0] == product_id for row in ctx.rows(ctx.paths.products)):
            ctx.say(f"Product ID {product_id} already exists. Nothing was saved.")
            return

        ctx.append_rows(
            ctx.paths.products,
            [[product_id, product_name]],
            PRODUCT_HEADERS,
        )
        ctx.say(f"Product {product_name} added successfully.")


class UpdateProductCommand(Command):
    def execute(self) -> None:
        ctx = self.context
        ctx.say("\n===== Update Product =====")
        product_id = ctx.ask("Enter Product ID to update: ")
        product_name = ctx.ask("Enter new Product Name: ")
        if not (product_id and product_name):
            ctx.say("Product ID and new name are required. Nothing was changed.")
            return

        matches = [
            row for row in ctx.rows(ctx.paths.products)
            if row and row[0] == product_id
        ]
        if not matches:
            ctx.say(f"Unknown Product ID '{product_id}'. Nothing was changed.")
            return
        if len(matches) > 1:
            ctx.say(f"Product ID '{product_id}' is not unique. Nothing was changed.")
            return

        try:
            ctx.update_row(
                ctx.paths.products,
                product_id,
                [product_id, product_name],
                PRODUCT_HEADERS,
            )
        except (OSError, ValueError) as error:
            ctx.say(f"Product update failed: {error}")
            return
        ctx.say(f"Product {product_id} updated to {product_name}.")


class AddSaleCommand(Command):
    def execute(self) -> None:
        ctx = self.context
        ctx.say("\n===== Add New Sale =====")
        branch_id = ctx.ask("Enter Branch ID: ")
        product_id = ctx.ask("Enter Product ID: ")
        amount_text = ctx.ask("Enter Amount Sold (LKR): ")

        if not any(row[0] == branch_id for row in ctx.rows(ctx.paths.branches)):
            ctx.say(f"Unknown Branch ID '{branch_id}'. Add the branch first. Nothing was saved.")
            return
        if not any(row[0] == product_id for row in ctx.rows(ctx.paths.products)):
            ctx.say(f"Unknown Product ID '{product_id}'. Nothing was saved.")
            return
        try:
            amount = float(amount_text)
        except ValueError:
            ctx.say("Amount must be a number. Nothing was saved.")
            return
        if not math.isfinite(amount):
            ctx.say("Amount must be a number. Nothing was saved.")
            return
        if amount <= 0:
            ctx.say("Amount must be greater than zero. Nothing was saved.")
            return

        sale_date = ctx.today_fn().isoformat()
        ctx.append_rows(
            ctx.paths.sales, [[branch_id, product_id, amount_text, sale_date]], SALE_HEADERS
        )
        ctx.say("Sale added successfully.")


# ------------------------------------------------------------------- analyses


class MonthlySalesAnalysisCommand(Command):
    """Sales of one branch, optionally limited to a ``YYYY-MM`` month."""

    def __init__(
        self,
        context: AppContext,
        branch_id: str,
        month: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ):
        super().__init__(context)
        self.branch_id = branch_id
        self.month = month or None
        self.start_date = start_date or None
        self.end_date = end_date or None

    def execute(self) -> None:
        ctx = self.context
        try:
            summary = analysis.branch_sales_summary(
                ctx.sales(), self.branch_id, self.month, self.start_date, self.end_date
            )
        except ValueError as error:
            ctx.say(str(error))
            return

        has_filter = bool(summary.month or summary.start_date or summary.end_date)
        period_text = _period_label(summary.month, summary.start_date, summary.end_date)
        period = f" ({period_text})" if has_filter else ""
        ctx.say(f"\n===== Sales Analysis - Branch {self.branch_id}{period} =====")
        if not summary.amounts:
            ctx.say(f"No sales data found for Branch ID {self.branch_id}{period}.")
            return

        ctx.say(f"Total Sales: {format_lkr(summary.total)}")
        ctx.say(f"Average Sales: {format_lkr(summary.average)}")
        if ctx.show_plots:
            plots.plot_branch_histogram(summary)


class PriceAnalysisCommand(Command):
    def __init__(
        self,
        context: AppContext,
        product_id: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ):
        super().__init__(context)
        self.product_id = product_id
        self.start_date = start_date or None
        self.end_date = end_date or None

    def execute(self) -> None:
        ctx = self.context
        try:
            start, end = analysis.validate_date_range(self.start_date, self.end_date)
            summary = analysis.price_summary(ctx.sales(), self.product_id, start, end)
        except ValueError as error:
            ctx.say(str(error))
            return
        has_filter = bool(start or end)
        period = f" ({_period_label(None, start, end)})" if has_filter else ""
        ctx.say(f"\n===== Price Analysis - Product {self.product_id}{period} =====")
        if not summary.amounts:
            ctx.say(f"No sales data found for Product ID {self.product_id}{period}.")
            return

        ctx.say(f"Average Price: {format_lkr(summary.average)}")
        ctx.say(f"Maximum Price: {format_lkr(summary.maximum)}")
        ctx.say(f"Minimum Price: {format_lkr(summary.minimum)}")
        ctx.say(f"Median Price: {format_lkr(summary.median)}")
        if ctx.show_plots:
            plots.plot_price_boxplot(summary)


class WeeklySalesAnalysisCommand(Command):
    def execute(self) -> None:
        ctx = self.context
        ctx.say("\n===== Weekly Sales Analysis - Supermarket Network =====")
        summary = analysis.weekly_summary(ctx.sales(), ctx.today_fn())
        ctx.say(f"Week: {summary.week_start} to {summary.week_end}")
        ctx.say(f"Total Sales for the Week: {format_lkr(summary.total)}")
        ctx.say(f"Average Daily Sales: {format_lkr(summary.average_daily)}")
        ctx.say(f"Average Sale Value: {format_lkr(summary.average_sale)}")


class TotalSalesAmountAnalysisCommand(Command):
    def __init__(
        self,
        context: AppContext,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ):
        super().__init__(context)
        self.start_date = start_date or None
        self.end_date = end_date or None

    def execute(self) -> None:
        ctx = self.context
        try:
            summary = analysis.total_summary(ctx.sales(), self.start_date, self.end_date)
        except ValueError as error:
            ctx.say(str(error))
            return
        period = _period_label(None, summary.start_date, summary.end_date)
        ctx.say(f"\n===== Total Sales Analysis ({period}) =====")
        ctx.say(f"Number of Sales: {summary.transactions}")
        ctx.say(f"Total Sales Amount: {format_lkr(summary.total)}")


class AllBranchesMonthlySalesAnalysisCommand(Command):
    def __init__(
        self,
        context: AppContext,
        month: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ):
        super().__init__(context)
        self.month = month or None
        self.start_date = start_date or None
        self.end_date = end_date or None

    def execute(self) -> None:
        ctx = self.context
        try:
            branch_ids = [row[0] for row in ctx.rows(ctx.paths.branches)]
            totals = analysis.branch_totals(
                ctx.sales(), branch_ids, self.month, self.start_date, self.end_date
            )
            start, end = analysis.validate_date_range(self.start_date, self.end_date)
        except ValueError as error:
            ctx.say(str(error))
            return

        has_filter = bool(self.month or start or end)
        period = f" ({_period_label(self.month, start, end)})" if has_filter else ""
        ctx.say(f"\n===== Sales Analysis of All Branches{period} =====")
        if not totals:
            ctx.say("No branches or sales found.")
            return
        for branch_id, total in totals.items():
            ctx.say(f"Branch ID: {branch_id}, Total Sales: {format_lkr(total)}")
        if ctx.show_plots:
            plots.plot_branch_totals(totals, self.month, start, end)


class ExportReportCommand(Command):
    """Export a filtered sales summary to a new CSV file."""

    def execute(self) -> None:
        ctx = self.context
        ctx.say("\n===== Export Sales Report =====")
        ctx.say("1. One branch summary")
        ctx.say("2. One product summary")
        ctx.say("3. Network total summary")
        ctx.say("4. Totals for all branches")
        report_type = ctx.ask("Choose report type (1-4): ")
        if report_type not in {"1", "2", "3", "4"}:
            ctx.say("Invalid report type. Nothing was exported.")
            return

        entity_id = None
        if report_type == "1":
            entity_id = ctx.ask("Enter Branch ID: ")
        elif report_type == "2":
            entity_id = ctx.ask("Enter Product ID: ")

        start_text = ctx.ask("Enter start date YYYY-MM-DD (blank for no lower bound): ")
        end_text = ctx.ask("Enter end date YYYY-MM-DD (blank for no upper bound): ")
        output_path = ctx.ask("Enter new .csv report path: ")
        if not output_path:
            ctx.say("A report path is required. Nothing was exported.")
            return

        try:
            start, end = analysis.validate_date_range(start_text or None, end_text or None)
            headers, rows = self._report_rows(report_type, entity_id, start, end)
            path = export_csv_report(output_path, headers, rows)
        except (OSError, ValueError) as error:
            ctx.say(f"Export failed: {error}")
            return
        ctx.say(f"Report exported to {path}")

    def _report_rows(self, report_type, entity_id, start, end):
        ctx = self.context
        start_label = start.isoformat() if start else ""
        end_label = end.isoformat() if end else ""
        if report_type == "1":
            summary = analysis.branch_sales_summary(
                ctx.sales(), entity_id, start_date=start, end_date=end
            )
            return (
                ["Branch ID", "Start Date", "End Date", "Transactions", "Total Sales (LKR)", "Average Sale (LKR)"],
                [[entity_id, start_label, end_label, summary.count, f"{summary.total:.2f}", f"{summary.average:.2f}"]],
            )
        if report_type == "2":
            summary = analysis.price_summary(ctx.sales(), entity_id, start, end)
            metrics = (
                [f"{summary.average:.2f}", f"{summary.maximum:.2f}", f"{summary.minimum:.2f}", f"{summary.median:.2f}"]
                if summary.amounts
                else ["", "", "", ""]
            )
            return (
                ["Product ID", "Start Date", "End Date", "Transactions", "Average Sale (LKR)", "Maximum Sale (LKR)", "Minimum Sale (LKR)", "Median Sale (LKR)"],
                [[entity_id, start_label, end_label, summary.count, *metrics]],
            )
        if report_type == "3":
            summary = analysis.total_summary(ctx.sales(), start, end)
            return (
                ["Start Date", "End Date", "Transactions", "Total Sales (LKR)"],
                [[start_label, end_label, summary.transactions, f"{summary.total:.2f}"]],
            )

        branch_ids = [row[0] for row in ctx.rows(ctx.paths.branches)]
        totals = analysis.branch_totals(
            ctx.sales(), branch_ids, start_date=start, end_date=end
        )
        return (
            ["Branch ID", "Start Date", "End Date", "Total Sales (LKR)"],
            [
                [branch_id, start_label, end_label, f"{total:.2f}"]
                for branch_id, total in totals.items()
            ],
        )


class DetailedSalesReportsCommand(Command):
    """Interactive drill-downs: product ranking, trends, and branch comparisons."""

    def execute(self) -> None:
        ctx = self.context
        ctx.say("\n===== Detailed Sales Reports =====")
        ctx.say("1. Product revenue by branch")
        ctx.say("2. Network sales trend")
        ctx.say("3. Branch comparison")
        report_type = ctx.ask("Choose report type (1-3): ")
        if report_type not in {"1", "2", "3"}:
            ctx.say("Invalid report type.")
            return

        branch_id = None
        granularity = None
        if report_type == "1":
            branch_id = ctx.ask("Enter Branch ID: ")
        elif report_type == "2":
            granularity = ctx.ask("Group trend by day or month: ").lower()
        start_text = ctx.ask("Enter start date YYYY-MM-DD (blank for no lower bound): ")
        end_text = ctx.ask("Enter end date YYYY-MM-DD (blank for no upper bound): ")

        try:
            start, end = analysis.validate_date_range(start_text or None, end_text or None)
            if report_type == "1":
                self._product_ranking(branch_id, start, end)
            elif report_type == "2":
                self._sales_trend(granularity, start, end)
            else:
                self._branch_comparison(start, end)
        except ValueError as error:
            ctx.say(str(error))

    def _product_ranking(self, branch_id, start, end) -> None:
        ctx = self.context
        products = {
            row[0]: row[1]
            for row in ctx.rows(ctx.paths.products)
            if len(row) >= 2
        }
        summaries = analysis.branch_product_sales(
            ctx.sales(), branch_id, start, end
        )
        period = _period_label(None, start, end)
        ctx.say(f"\n===== Product Revenue: Branch {branch_id} ({period}) =====")
        if not summaries:
            ctx.say("No product sales found for this branch and date range.")
            return
        for rank, summary in enumerate(summaries, start=1):
            name = products.get(summary.product_id, "Unknown product")
            ctx.say(
                f"{rank}. {summary.product_id} - {name}: "
                f"{format_lkr(summary.total)} revenue, {summary.transactions} sales, "
                f"{format_lkr(summary.average)} average"
            )

    def _sales_trend(self, granularity, start, end) -> None:
        ctx = self.context
        summaries = analysis.sales_trend(
            ctx.sales(), granularity, start, end
        )
        period = _period_label(None, start, end)
        ctx.say(f"\n===== {granularity.title()} Sales Trend ({period}) =====")
        if not summaries:
            ctx.say("No sales found for this date range.")
            return
        for summary in summaries:
            ctx.say(
                f"{summary.period}: {format_lkr(summary.total)} across "
                f"{summary.transactions} sales"
            )

    def _branch_comparison(self, start, end) -> None:
        ctx = self.context
        branches = {
            row[0]: row[1]
            for row in ctx.rows(ctx.paths.branches)
            if len(row) >= 2
        }
        totals = analysis.branch_totals(
            ctx.sales(), branches.keys(), start_date=start, end_date=end
        )
        period = _period_label(None, start, end)
        ctx.say(f"\n===== Branch Comparison ({period}) =====")
        if not totals:
            ctx.say("No branches or sales found.")
            return
        ranked = sorted(totals.items(), key=lambda item: (-item[1], item[0]))
        for rank, (branch_id, total) in enumerate(ranked, start=1):
            name = branches.get(branch_id, "Unknown branch")
            ctx.say(f"{rank}. {branch_id} - {name}: {format_lkr(total)}")


class DataMaintenanceCommand(Command):
    """Run a data-quality audit or create a timestamped CSV backup."""

    def execute(self) -> None:
        ctx = self.context
        ctx.say("\n===== Data Maintenance =====")
        ctx.say("1. Audit CSV data")
        ctx.say("2. Back up all CSV data")
        choice = ctx.ask("Choose an action (1-2): ")
        if choice == "1":
            self._audit()
        elif choice == "2":
            self._backup()
        else:
            ctx.say("Invalid maintenance action.")

    def _audit(self) -> None:
        ctx = self.context
        report = audit_data(
            ctx.paths,
            row_reader=ctx.rows,
            check_headers=ctx.store.backend == "csv",
        )
        ctx.say(f"Rows scanned: {report.rows_scanned}")
        if report.issue_count == 0:
            ctx.say("Data audit passed. No issues found.")
            return
        ctx.say(f"Issues found: {report.issue_count}")
        for issue in report.issues:
            ctx.say(f"{issue.file_name}:{issue.row_number}: {issue.message}")
        if report.details_truncated:
            ctx.say("Additional issue details omitted after the display limit.")

    def _backup(self) -> None:
        ctx = self.context
        backup_root = ctx.ask("Backup folder [backups]: ") or "backups"
        try:
            if ctx.store.backend == "sqlite":
                backup_path = ctx.store.backup(backup_root)
            else:
                backup_path = create_backup(ctx.paths, backup_root)
        except (OSError, ValueError) as error:
            ctx.say(f"Backup failed: {error}")
            return
        ctx.say(f"Backup created at {backup_path}")
