"""Sales analysis: pure functions with no printing, plotting or file access.

Every function consumes an iterable of ``Sale`` objects in a single pass, so the
same code works on a 200-row sample or a million-row file streamed from disk.
"""

from __future__ import annotations

import logging
import math
import statistics
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Dict, Iterable, Iterator, List, Optional, Sequence

logger = logging.getLogger(__name__)

DATE_FORMATS = ("%Y-%m-%d", "%m/%d/%Y")


@dataclass(frozen=True)
class Sale:
    """One validated row of sales.csv."""

    branch_id: str
    product_id: str
    amount: float
    date: date


def parse_date(text: str) -> date:
    """Parse ``YYYY-MM-DD`` or ``MM/DD/YYYY``."""
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(text.strip(), fmt).date()
        except ValueError:
            continue
    raise ValueError(f"time data '{text}' does not match any known format")


def parse_sale(row: Sequence[str]) -> Sale:
    """Convert a CSV row into a ``Sale``. Raises ``ValueError`` on bad data."""
    if len(row) < 4:
        raise ValueError(f"expected 4 columns, got {len(row)}")
    amount = float(row[2])
    if not math.isfinite(amount) or amount <= 0:
        raise ValueError(f"amount must be a finite positive number: {row[2]!r}")
    return Sale(row[0].strip(), row[1].strip(), amount, parse_date(row[3]))


def iter_sales(rows: Iterable[Sequence[str]]) -> Iterator[Sale]:
    """Yield valid sales and skip (with a log warning) any malformed rows."""
    for row in rows:
        try:
            yield parse_sale(row)
        except ValueError as error:
            logger.warning("Skipping malformed sales row %r: %s", list(row), error)


def validate_month(month: Optional[str]) -> Optional[str]:
    """Return ``month`` unchanged if it is ``YYYY-MM`` (or None); else raise ValueError."""
    if month is None:
        return None
    try:
        datetime.strptime(month, "%Y-%m")
    except ValueError:
        raise ValueError(f"Invalid month '{month}'. Use the format YYYY-MM.") from None
    return month


def _in_month(sale: Sale, month: Optional[str]) -> bool:
    return month is None or sale.date.strftime("%Y-%m") == month


# --------------------------------------------------------------------------- results


@dataclass(frozen=True)
class BranchSalesSummary:
    branch_id: str
    month: Optional[str]
    amounts: List[float] = field(repr=False)

    @property
    def count(self) -> int:
        return len(self.amounts)

    @property
    def total(self) -> float:
        return sum(self.amounts)

    @property
    def average(self) -> float:
        return self.total / self.count if self.amounts else 0.0


@dataclass(frozen=True)
class PriceSummary:
    product_id: str
    amounts: List[float] = field(repr=False)

    @property
    def count(self) -> int:
        return len(self.amounts)

    @property
    def average(self) -> float:
        return statistics.fmean(self.amounts)

    @property
    def maximum(self) -> float:
        return max(self.amounts)

    @property
    def minimum(self) -> float:
        return min(self.amounts)

    @property
    def median(self) -> float:
        return statistics.median(self.amounts)


@dataclass(frozen=True)
class WeeklySummary:
    week_start: date
    week_end: date
    transactions: int
    total: float

    @property
    def average_sale(self) -> float:
        """Mean value of a single sale in the week."""
        return self.total / self.transactions if self.transactions else 0.0

    @property
    def average_daily(self) -> float:
        """Total sales divided by the 7 days of the week."""
        return self.total / 7


@dataclass(frozen=True)
class TotalSummary:
    transactions: int
    total: float


# ----------------------------------------------------------------------- analyses


def branch_sales_summary(
    sales: Iterable[Sale], branch_id: str, month: Optional[str] = None
) -> BranchSalesSummary:
    """Sales amounts of one branch, optionally limited to a ``YYYY-MM`` month."""
    month = validate_month(month)
    amounts = [
        s.amount for s in sales if s.branch_id == branch_id and _in_month(s, month)
    ]
    return BranchSalesSummary(branch_id, month, amounts)


def price_summary(sales: Iterable[Sale], product_id: str) -> PriceSummary:
    """All sales amounts recorded for one product."""
    return PriceSummary(product_id, [s.amount for s in sales if s.product_id == product_id])


def week_bounds(today: date) -> tuple[date, date]:
    """Monday and Sunday of the week containing ``today``."""
    start = today - timedelta(days=today.weekday())
    return start, start + timedelta(days=6)


def weekly_summary(sales: Iterable[Sale], today: Optional[date] = None) -> WeeklySummary:
    """Network-wide sales for the current Monday-to-Sunday week (inclusive)."""
    start, end = week_bounds(today or date.today())
    amounts = [s.amount for s in sales if start <= s.date <= end]
    return WeeklySummary(start, end, len(amounts), sum(amounts))


def total_summary(sales: Iterable[Sale]) -> TotalSummary:
    """Number of sales and their combined value."""
    count = 0
    total = 0.0
    for sale in sales:
        count += 1
        total += sale.amount
    return TotalSummary(count, total)


def branch_totals(
    sales: Iterable[Sale],
    branch_ids: Iterable[str] = (),
    month: Optional[str] = None,
) -> Dict[str, float]:
    """Total sales per branch. Known branches with no sales appear with 0.

    Sales that reference a branch missing from ``branch_ids`` are still counted so
    that the figures always add up to the network total.
    """
    month = validate_month(month)
    totals: Dict[str, float] = defaultdict(float)
    for branch_id in branch_ids:
        totals[branch_id] += 0.0
    for sale in sales:
        if _in_month(sale, month):
            totals[sale.branch_id] += sale.amount
    return dict(totals)
