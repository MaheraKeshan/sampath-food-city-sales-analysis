"""Matplotlib charts. Imported lazily so the app and its tests run without a display."""

from __future__ import annotations

from typing import Dict

from sampath_sales.analysis import BranchSalesSummary, PriceSummary


def _pyplot():
    import matplotlib.pyplot as plt

    return plt


def plot_branch_histogram(summary: BranchSalesSummary) -> None:
    plt = _pyplot()
    period = summary.month or "all dates"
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
    plt.title(f"Sales Amount Distribution - Product {summary.product_id}")
    plt.ylabel("Sales Amount (LKR)")
    plt.grid(True)
    plt.show()


def plot_branch_totals(totals: Dict[str, float], month: str | None = None) -> None:
    plt = _pyplot()
    plt.figure(figsize=(10, 6))
    plt.bar(list(totals.keys()), list(totals.values()))
    plt.title(f"Sales by Branch ({month or 'all dates'})")
    plt.xlabel("Branch ID")
    plt.ylabel("Total Sales (LKR)")
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    plt.show()
