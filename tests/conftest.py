"""Shared fixtures: an isolated data folder and a scripted, output-capturing context."""

from __future__ import annotations

import csv
from datetime import date

import pytest

from sampath_sales.auth import hash_password
from sampath_sales.commands import AppContext
from sampath_sales.config import (
    BRANCH_HEADERS,
    PRODUCT_HEADERS,
    SALE_HEADERS,
    USER_HEADERS,
    DataPaths,
)

FIXED_TODAY = date(2024, 12, 11)  # a Wednesday; its week is Mon 9 Dec to Sun 15 Dec


def write_csv(path, headers, rows):
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(headers)
        writer.writerows(rows)


@pytest.fixture
def paths(tmp_path) -> DataPaths:
    data_paths = DataPaths(tmp_path)
    write_csv(
        data_paths.users,
        USER_HEADERS,
        [["admin", hash_password("admin123", iterations=1000), "admin"]],
    )
    write_csv(data_paths.branches, BRANCH_HEADERS, [["B001", "Main Branch", "Colombo"]])
    write_csv(data_paths.products, PRODUCT_HEADERS, [["P001", "Rice"], ["P002", "Sugar"]])
    write_csv(data_paths.sales, SALE_HEADERS, [])
    return data_paths


class Session:
    """Bundles a context with the lines it printed, for easy assertions."""

    def __init__(self, paths, inputs):
        self.output: list[str] = []
        self._inputs = iter(inputs)
        self.context = AppContext(
            paths=paths,
            show_plots=False,
            input_fn=lambda prompt: next(self._inputs),
            output_fn=self.output.append,
            today_fn=lambda: FIXED_TODAY,
            user_role="admin",
        )

    @property
    def text(self) -> str:
        return "\n".join(self.output)


@pytest.fixture
def make_session(paths):
    def factory(inputs=()):
        return Session(paths, inputs)

    return factory


@pytest.fixture
def add_sales(paths):
    """Append raw sale rows (branch, product, amount, date) to the test sales file."""

    def adder(rows):
        with open(paths.sales, "a", newline="", encoding="utf-8") as file:
            csv.writer(file).writerows(rows)

    return adder
