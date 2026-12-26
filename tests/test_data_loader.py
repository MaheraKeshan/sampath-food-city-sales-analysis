"""Factory, Singleton, loader and analysis-function unit tests."""

from __future__ import annotations

from datetime import date

import pytest

from sampath_sales import analysis
from sampath_sales.data_loader import CSVDataLoader, DataLoader, DataLoaderFactory
from sampath_sales.storage import append_rows, ensure_csv, update_csv_row


def test_factory_is_a_singleton():
    assert DataLoaderFactory() is DataLoaderFactory()


def test_factory_creates_csv_loader(tmp_path):
    loader = DataLoaderFactory().create_loader(tmp_path / "x.csv")
    assert isinstance(loader, CSVDataLoader)


def test_factory_rejects_unsupported_type(tmp_path):
    with pytest.raises(ValueError, match="Unsupported file type"):
        DataLoaderFactory().create_loader(tmp_path / "x.json")


def test_factory_can_be_extended_without_modification(tmp_path):
    class UpperCaseLoader(DataLoader):
        def iter_rows(self):
            yield ["custom"]

    DataLoaderFactory.register(".custom", UpperCaseLoader)
    try:
        assert DataLoaderFactory().create_loader(tmp_path / "a.custom").load_data() == [["custom"]]
    finally:
        DataLoaderFactory._registry.pop(".custom")


def test_loader_missing_file_returns_no_rows(tmp_path):
    assert CSVDataLoader(tmp_path / "missing.csv").load_data() == []


def test_loader_header_only_and_completely_empty_files(tmp_path):
    header_only = tmp_path / "h.csv"
    header_only.write_text("A,B\n")
    empty = tmp_path / "e.csv"
    empty.write_text("")  # the old loader crashed here with StopIteration

    assert CSVDataLoader(header_only).load_data() == []
    assert CSVDataLoader(empty).load_data() == []


def test_loader_skips_header_and_blank_lines(tmp_path):
    path = tmp_path / "d.csv"
    path.write_text("A,B\n1,2\n\n3,4\n")
    assert CSVDataLoader(path).load_data() == [["1", "2"], ["3", "4"]]


def test_loader_handles_commas_and_quotes(tmp_path):
    ensure_csv(tmp_path / "b.csv", ["id", "name"])
    append_rows(tmp_path / "b.csv", [["B1", 'Fort, "Colombo"']], ["id", "name"])
    assert CSVDataLoader(tmp_path / "b.csv").load_data() == [["B1", 'Fort, "Colombo"']]


def test_chunked_loading_returns_every_row_exactly_once(tmp_path):
    path = tmp_path / "big.csv"
    path.write_text("n\n" + "".join(f"{i}\n" for i in range(25)))

    chunks = list(CSVDataLoader(path).load_data_in_chunks(chunk_size=10))
    assert [len(c) for c in chunks] == [10, 10, 5]
    assert [int(r[0]) for c in chunks for r in c] == list(range(25))


def test_chunk_size_must_be_positive(tmp_path):
    with pytest.raises(ValueError):
        list(CSVDataLoader(tmp_path / "x.csv").load_data_in_chunks(0))


def test_append_rows_creates_file_with_header(tmp_path):
    path = tmp_path / "new" / "f.csv"
    append_rows(path, [["1", "2"]], ["A", "B"])
    assert path.read_text().splitlines() == ["A,B", "1,2"]


def test_update_csv_row_replaces_only_one_unique_record(tmp_path):
    path = tmp_path / "products.csv"
    path.write_text("Product ID,Product Name\nP1,Rice\nP2,Sugar\n", encoding="utf-8")

    update_csv_row(path, "P2", ["P2", "Brown Sugar"], ["Product ID", "Product Name"])
    assert path.read_text(encoding="utf-8").splitlines() == [
        "Product ID,Product Name",
        "P1,Rice",
        "P2,Brown Sugar",
    ]

    original = path.read_text(encoding="utf-8")
    with pytest.raises(ValueError, match="not found"):
        update_csv_row(path, "P9", ["P9", "Unknown"], ["Product ID", "Product Name"])
    assert path.read_text(encoding="utf-8") == original

    path.write_text(original + "P2,Duplicate\n", encoding="utf-8")
    original = path.read_text(encoding="utf-8")
    with pytest.raises(ValueError, match="not unique"):
        update_csv_row(path, "P2", ["P2", "Changed"], ["Product ID", "Product Name"])
    assert path.read_text(encoding="utf-8") == original


# --------------------------------------------------------------- analysis unit tests


def sale(branch="B1", product="P1", amount=10.0, day=date(2024, 12, 1)):
    return analysis.Sale(branch, product, amount, day)


def test_parse_date_formats():
    assert analysis.parse_date("2024-12-01") == date(2024, 12, 1)
    assert analysis.parse_date("12/01/2024") == date(2024, 12, 1)
    with pytest.raises(ValueError):
        analysis.parse_date("01-12-2024")


def test_week_bounds_for_every_weekday():
    for offset in range(7):
        today = date(2024, 12, 9 + offset)
        assert analysis.week_bounds(today) == (date(2024, 12, 9), date(2024, 12, 15))


def test_streams_are_consumed_in_a_single_pass():
    """Analyses must work on generators (needed for million-row files)."""
    generator = (sale(amount=float(i)) for i in range(1, 5))
    assert analysis.total_summary(generator) == analysis.TotalSummary(4, 10.0)


def test_summaries_on_empty_input_are_safe():
    assert analysis.branch_sales_summary([], "B1").average == 0.0
    assert analysis.weekly_summary([], date(2024, 12, 11)).average_sale == 0.0
    assert analysis.total_summary([]) == analysis.TotalSummary(0, 0.0)
    assert analysis.branch_totals([]) == {}


def test_median_of_even_count_is_mean_of_middle_pair():
    summary = analysis.price_summary([sale(amount=a) for a in (1, 2, 3, 10)], "P1")
    assert summary.median == 2.5


def test_date_range_filters_are_inclusive_across_analyses():
    sales = [
        sale(amount=10, day=date(2024, 11, 30)),
        sale(amount=20, day=date(2024, 12, 1)),
        sale(amount=30, day=date(2024, 12, 2)),
        sale(amount=40, day=date(2024, 12, 3)),
    ]

    branch = analysis.branch_sales_summary(
        sales, "B1", start_date="2024-12-01", end_date="2024-12-02"
    )
    product = analysis.price_summary(sales, "P1", "2024-12-01", "2024-12-02")
    total = analysis.total_summary(sales, "2024-12-01", "2024-12-02")
    branches = analysis.branch_totals(
        sales, ["B1", "B2"], start_date="2024-12-01", end_date="2024-12-02"
    )

    assert branch.amounts == [20, 30]
    assert (branch.start_date, branch.end_date) == (
        date(2024, 12, 1),
        date(2024, 12, 2),
    )
    assert product.amounts == [20, 30]
    assert total == analysis.TotalSummary(
        2, 50.0, date(2024, 12, 1), date(2024, 12, 2)
    )
    assert branches == {"B1": 50.0, "B2": 0.0}


def test_date_range_allows_one_sided_bounds_and_rejects_reversed_range():
    sales = [sale(day=date(2024, 12, day)) for day in (1, 2, 3)]
    assert analysis.total_summary(sales, end_date="2024-12-02").total == 20.0
    assert analysis.total_summary(sales, start_date="2024-12-02").total == 20.0
    with pytest.raises(ValueError, match="Start date"):
        analysis.total_summary(sales, "2024-12-03", "2024-12-01")
    with pytest.raises(ValueError, match="Invalid date range"):
        analysis.total_summary(sales, "2024-13-01", "2024-12-31")


def test_month_and_date_range_cannot_be_combined():
    with pytest.raises(ValueError, match="either a month or a date range"):
        analysis.branch_totals([], month="2024-12", start_date="2024-12-01")


def test_branch_product_sales_ranks_revenue_within_inclusive_dates():
    sales = [
        sale(branch="B1", product="P1", amount=100, day=date(2024, 12, 1)),
        sale(branch="B1", product="P2", amount=300, day=date(2024, 12, 2)),
        sale(branch="B1", product="P2", amount=50, day=date(2024, 12, 3)),
        sale(branch="B2", product="P3", amount=900, day=date(2024, 12, 2)),
        sale(branch="B1", product="P4", amount=500, day=date(2024, 12, 4)),
    ]

    ranked = analysis.branch_product_sales(
        sales, "B1", "2024-12-01", "2024-12-03"
    )

    assert [(item.product_id, item.transactions, item.total) for item in ranked] == [
        ("P2", 2, 350),
        ("P1", 1, 100),
    ]
    assert ranked[0].average == 175


def test_sales_trend_groups_by_day_or_month_and_rejects_invalid_granularity():
    sales = [
        sale(amount=10, day=date(2024, 12, 1)),
        sale(amount=20, day=date(2024, 12, 1)),
        sale(amount=30, day=date(2025, 1, 1)),
    ]

    daily = analysis.sales_trend(sales, "day", "2024-12-01", "2024-12-31")
    monthly = analysis.sales_trend(sales, "month")

    assert [(item.period, item.transactions, item.total) for item in daily] == [
        ("2024-12-01", 2, 30)
    ]
    assert [(item.period, item.total) for item in monthly] == [
        ("2024-12", 30),
        ("2025-01", 30),
    ]
    with pytest.raises(ValueError, match="day.*month"):
        analysis.sales_trend(sales, "week")


@pytest.mark.parametrize(
    "amount", ["0", "-1", "nan", "inf", "-inf", "1e999", "not-a-number"]
)
def test_invalid_sale_amounts_are_rejected(amount):
    with pytest.raises(ValueError):
        analysis.parse_sale(["B1", "P1", amount, "2024-12-01"])


def test_iter_sales_skips_invalid_amounts_without_corrupting_totals():
    rows = [
        ["B1", "P1", "10", "2024-12-01"],
        ["B1", "P1", "nan", "2024-12-01"],
        ["B1", "P1", "inf", "2024-12-01"],
        ["B1", "P1", "0", "2024-12-01"],
    ]

    parsed = list(analysis.iter_sales(rows))
    assert len(parsed) == 1
    assert analysis.total_summary(parsed) == analysis.TotalSummary(1, 10.0)


def test_large_dataset_streams_through_all_analyses(tmp_path):
    """100,000 rows read lazily from disk give correct totals."""
    path = tmp_path / "sales.csv"
    with path.open("w") as file:
        file.write("Branch ID,Product ID,Amount Sold,Date\n")
        for i in range(100_000):
            file.write(f"B00{i % 4 + 1},P00{i % 5 + 1},10.00,2024-12-1{i % 5}\n")

    def sales():
        return analysis.iter_sales(CSVDataLoader(path).iter_rows())

    assert analysis.total_summary(sales()) == analysis.TotalSummary(100_000, 1_000_000.0)
    totals = analysis.branch_totals(sales())
    assert sorted(totals) == ["B001", "B002", "B003", "B004"]
    assert sum(totals.values()) == 1_000_000.0
