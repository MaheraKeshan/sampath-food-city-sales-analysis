#!/usr/bin/env python3
"""Generate sample data files for the sales analysis system.

Examples
--------
Small demo data set (what ships in ``data/``)::

    python scripts/generate_sample_data.py --rows 200 --seed 42 --end-date 2024-12-15

A large data set for testing performance (streamed to disk, ~1 million rows)::

    python scripts/generate_sample_data.py --rows 1000000 --output-dir large_data

Demo logins created: admin/admin123 (admin), manager/password (manager), staff/123456 (staff).
These are for demonstration only. Never reuse them anywhere real.
"""

from __future__ import annotations

import argparse
import csv
import random
import sys
from datetime import date, timedelta
from pathlib import Path

# Allow running without installing the package.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sampath_sales.auth import hash_password  # noqa: E402
from sampath_sales.config import (  # noqa: E402
    BRANCH_HEADERS,
    PRODUCT_HEADERS,
    SALE_HEADERS,
    USER_HEADERS,
    DataPaths,
)

DEMO_USERS = [
    ("admin", "admin123", "admin"),
    ("manager", "password", "manager"),
    ("staff", "123456", "staff"),
]
BRANCHES = [
    ["B001", "Main Branch", "Colombo"],
    ["B002", "Sub Branch 1", "Kandy"],
    ["B003", "Sub Branch 2", "Galle"],
    ["B004", "Sub Branch 3", "Jaffna"],
]
PRODUCTS = [
    ["P001", "Rice"],
    ["P002", "Sugar"],
    ["P003", "Milk Powder"],
    ["P004", "Biscuits"],
    ["P005", "Tea"],
]


def write_csv(path: Path, headers, rows) -> None:
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(headers)
        writer.writerows(rows)


def sales_rows(count: int, end_date: date, days: int, rng: random.Random):
    """Yield ``count`` random sales lazily so huge files never sit in memory."""
    for _ in range(count):
        sale_date = end_date - timedelta(days=rng.randint(0, days - 1))
        yield [
            rng.choice(BRANCHES)[0],
            rng.choice(PRODUCTS)[0],
            f"{rng.uniform(100, 25_000):.2f}",
            sale_date.isoformat(),
        ]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--rows", type=int, default=200, help="number of sales rows")
    parser.add_argument("--output-dir", default="data", help="where to write the CSV files")
    parser.add_argument("--seed", type=int, default=None, help="seed for repeatable data")
    parser.add_argument(
        "--end-date",
        type=date.fromisoformat,
        default=date.today(),
        help="latest sale date, YYYY-MM-DD (default: today)",
    )
    parser.add_argument("--days", type=int, default=30, help="spread sales over this many days")
    args = parser.parse_args()
    if args.rows < 0 or args.days < 1:
        parser.error("--rows must be >= 0 and --days must be >= 1")
    return args


def main() -> None:
    args = parse_args()
    paths = DataPaths(Path(args.output_dir))
    paths.directory.mkdir(parents=True, exist_ok=True)
    rng = random.Random(args.seed)

    write_csv(
        paths.users,
        USER_HEADERS,
        (
            [name, hash_password(password), role]
            for name, password, role in DEMO_USERS
        ),
    )
    write_csv(paths.branches, BRANCH_HEADERS, BRANCHES)
    write_csv(paths.products, PRODUCT_HEADERS, PRODUCTS)
    write_csv(paths.sales, SALE_HEADERS, sales_rows(args.rows, args.end_date, args.days, rng))
    print(f"Wrote {args.rows} sales rows and supporting files to {paths.directory}/")


if __name__ == "__main__":
    main()
