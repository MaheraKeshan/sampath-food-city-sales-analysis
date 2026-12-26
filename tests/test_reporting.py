"""Tests for CSV report generation and safe spreadsheet handling."""

from __future__ import annotations

import csv

import pytest

from sampath_sales.reporting import export_csv_report


def test_csv_export_writes_header_and_rows_and_escapes_formula_text(tmp_path):
    path = tmp_path / "report.csv"

    result = export_csv_report(path, ["Branch ID", "Total"], [["=1+1", "125.50"]])

    assert result == path
    with path.open(newline="", encoding="utf-8") as report:
        assert list(csv.reader(report)) == [["Branch ID", "Total"], ["'=1+1", "125.50"]]


def test_csv_export_rejects_non_csv_extension(tmp_path):
    with pytest.raises(ValueError, match=".csv extension"):
        export_csv_report(tmp_path / "report.txt", ["Value"], [[1]])


def test_csv_export_does_not_overwrite_existing_report(tmp_path):
    path = tmp_path / "report.csv"
    path.write_text("existing\n", encoding="utf-8")

    with pytest.raises(FileExistsError):
        export_csv_report(path, ["Value"], [[1]])

    assert path.read_text(encoding="utf-8") == "existing\n"
