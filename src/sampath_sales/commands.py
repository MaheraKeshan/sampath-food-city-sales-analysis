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
    SALE_HEADERS,
    DataPaths,
)
from sampath_sales.data_loader import DataLoaderFactory
from sampath_sales.storage import append_rows


@dataclass
class AppContext:
    """Everything a command needs from the outside world."""

    paths: DataPaths
    show_plots: bool = True
    input_fn: Callable[[str], str] = lambda prompt: input(prompt)
    output_fn: Callable[..., None] = lambda message: print(message)
    today_fn: Callable[[], date] = date.today
    loader_factory: DataLoaderFactory = field(default_factory=DataLoaderFactory)

    def ask(self, prompt: str) -> str:
        return self.input_fn(prompt).strip()

    def say(self, message: str = "") -> None:
        self.output_fn(message)

    def rows(self, file_path) -> Iterator[List[str]]:
        return self.loader_factory.create_loader(file_path).iter_rows()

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

        append_rows(ctx.paths.branches, [[branch_id, branch_name, location]], BRANCH_HEADERS)
        ctx.say(f"Branch {branch_name} added successfully.")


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
        append_rows(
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
