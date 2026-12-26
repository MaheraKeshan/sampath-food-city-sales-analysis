"""Matplotlib charts. Imported lazily so the app and its tests run without a display."""

from __future__ import annotations

from typing import Dict

from sampath_sales.analysis import BranchSalesSummary, PriceSummary


def _pyplot():
    import matplotlib.pyplot as plt

    return plt


def _period_label(month=None, start_date=None, end_date=None) -> str:
    if month:
        return month
    if start_date or end_date:
        start = start_date.isoformat() if start_date else "beginning"
        end = end_date.isoformat() if end_date else "present"
        return f"{start} to {end}"
    return "all dates"


def plot_branch_histogram(summary: BranchSalesSummary) -> None:
    plt = _pyplot()
    period = _period_label(summary.month, summary.start_date, summary.end_date)
    plt.figure(figsize=(8, 5))
    plt.hist(summary.amounts, bins=10, edgecolor="black")
    plt.title(f"Sales Analysis - Branch {summary.branch_id} ({period})")
    plt.xlabel("Sales Amount (LKR)")
    plt.ylabel("Frequency")
    plt.grid(True)
    plt.show()


def plot_price_boxplot(summary: PriceSummary) -> None:
    plt = _pyplot()
    plt.figure(figsize=(8, 5))
    plt.boxplot(summary.amounts)
    period = _period_label(None, summary.start_date, summary.end_date)
    plt.title(f"Sales Amount Distribution - Product {summary.product_id} ({period})")
    plt.ylabel("Sales Amount (LKR)")
    plt.grid(True)
    plt.show()


def plot_branch_totals(
    totals: Dict[str, float],
    month: str | None = None,
    start_date=None,
    end_date=None,
) -> None:
    plt = _pyplot()
    plt.figure(figsize=(10, 6))
    plt.bar(list(totals.keys()), list(totals.values()))
    period = _period_label(month, start_date, end_date)
    plt.title(f"Sales by Branch ({period})")
    plt.xlabel("Branch ID")
    plt.ylabel("Total Sales (LKR)")
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    plt.show()
