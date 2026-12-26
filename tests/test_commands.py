"""Command tests. TC numbers refer to the original test plan."""

from __future__ import annotations

import csv

import pytest

from sampath_sales import plots
from sampath_sales.commands import (
    AddBranchCommand,
    AddProductCommand,
    AddSaleCommand,
    AllBranchesMonthlySalesAnalysisCommand,
    DetailedSalesReportsCommand,
    ExportReportCommand,
    MonthlySalesAnalysisCommand,
    PriceAnalysisCommand,
    TotalSalesAmountAnalysisCommand,
    UpdateProductCommand,
    WeeklySalesAnalysisCommand,
)
from sampath_sales.data_loader import CSVDataLoader


def read_rows(path):
    return CSVDataLoader(path).load_data()


# ------------------------------------------------------------ B. data entry


def test_tc3_add_branch_saves_row(make_session, paths):
    session = make_session(["B002", "Second Branch", "Kandy"])
    AddBranchCommand(session.context).execute()

    assert read_rows(paths.branches)[-1] == ["B002", "Second Branch", "Kandy"]
    assert "Branch Second Branch added successfully." in session.output


def test_add_branch_keeps_existing_rows(make_session, paths):
    AddBranchCommand(make_session(["B002", "Second", "Kandy"]).context).execute()
    assert [row[0] for row in read_rows(paths.branches)] == ["B001", "B002"]


def test_add_branch_rejects_duplicate_id(make_session, paths):
    session = make_session(["B001", "Copy", "Galle"])
    AddBranchCommand(session.context).execute()

    assert len(read_rows(paths.branches)) == 1
    assert "already exists" in session.text


def test_add_branch_rejects_blank_fields(make_session, paths):
    session = make_session(["B009", "", "Galle"])
    AddBranchCommand(session.context).execute()

    assert len(read_rows(paths.branches)) == 1
    assert "required" in session.text


def test_add_product_saves_a_new_product(make_session, paths):
    session = make_session(["P006", "Yogurt"])
    AddProductCommand(session.context).execute()

    assert read_rows(paths.products)[-1] == ["P006", "Yogurt"]
    assert "Product Yogurt added successfully." in session.text


@pytest.mark.parametrize(
    "inputs, expected_message",
    [
        (["P001", "Duplicate"], "already exists"),
        (["P006", ""], "required"),
        (["", "Yogurt"], "required"),
    ],
)
def test_add_product_rejects_duplicate_or_blank_fields(
    make_session, paths, inputs, expected_message
):
    before = read_rows(paths.products)
    session = make_session(inputs)
    AddProductCommand(session.context).execute()

    assert read_rows(paths.products) == before
    assert expected_message in session.text


def test_update_product_changes_the_matching_catalog_row(make_session, paths):
    session = make_session(["P001", "White Rice"])
    UpdateProductCommand(session.context).execute()

    assert read_rows(paths.products)[0] == ["P001", "White Rice"]
    assert read_rows(paths.products)[1] == ["P002", "Sugar"]
    assert "Product P001 updated to White Rice." in session.text


@pytest.mark.parametrize(
    "inputs, expected_message",
    [
        (["P999", "Unknown"], "Unknown Product ID"),
        (["P001", ""], "required"),
        (["", "Name"], "required"),
    ],
)
def test_update_product_rejects_unknown_or_blank_values(
    make_session, paths, inputs, expected_message
):
    before = read_rows(paths.products)
    session = make_session(inputs)
    UpdateProductCommand(session.context).execute()

    assert read_rows(paths.products) == before
    assert expected_message in session.text


def test_update_product_rejects_duplicate_catalog_ids_without_changes(
    make_session, paths
):
    with paths.products.open("a", encoding="utf-8") as product_file:
        product_file.write("P001,Duplicate\n")
    before = paths.products.read_text(encoding="utf-8")
    session = make_session(["P001", "New Name"])

    UpdateProductCommand(session.context).execute()

    assert paths.products.read_text(encoding="utf-8") == before
    assert "not unique" in session.text


def test_tc4_add_sale_saves_row_with_todays_date(make_session, paths):
    session = make_session(["B001", "P001", "1500.50"])
    AddSaleCommand(session.context).execute()

    assert read_rows(paths.sales) == [["B001", "P001", "1500.50", "2024-12-11"]]
    assert "Sale added successfully." in session.output


@pytest.mark.parametrize(
    "inputs, message",
    [
        (["B999", "P001", "100"], "Unknown Branch ID"),
        (["B001", "P999", "100"], "Unknown Product ID"),
        (["B001", "P001", "abc"], "must be a number"),
        (["B001", "P001", "-5"], "greater than zero"),
        (["B001", "P001", "0"], "greater than zero"),
        (["B001", "P001", "nan"], "must be a number"),
    ],
)
def test_tc12_add_sale_invalid_input_is_rejected(make_session, paths, inputs, message):
    session = make_session(inputs)
    AddSaleCommand(session.context).execute()

    assert read_rows(paths.sales) == []
    assert message in session.text


def test_tc13_data_persists_between_sessions(make_session, paths):
    AddBranchCommand(make_session(["B002", "Second", "Kandy"]).context).execute()
    AddSaleCommand(make_session(["B002", "P002", "250"]).context).execute()

    # A brand new session (as after a restart) sees the saved data.
    later = make_session()
    assert ["B002", "Second", "Kandy"] in list(later.context.rows(paths.branches))
    assert [s.amount for s in later.context.sales()] == [250.0]


# -------------------------------------------------------------- C. analyses


def test_tc5_monthly_branch_analysis(make_session, add_sales):
    add_sales([["B001", "P001", "100", "2024-12-01"], ["B001", "P002", "200", "2024-12-05"]])
    session = make_session()
    MonthlySalesAnalysisCommand(session.context, "B001").execute()

    assert "Total Sales: 300.00 LKR" in session.output
    assert "Average Sales: 150.00 LKR" in session.output


def test_monthly_branch_analysis_filters_by_month(make_session, add_sales):
    add_sales(
        [
            ["B001", "P001", "100", "2024-11-30"],
            ["B001", "P001", "400", "2024-12-01"],
            ["B001", "P001", "600", "2024-12-31"],
        ]
    )
    session = make_session()
    MonthlySalesAnalysisCommand(session.context, "B001", "2024-12").execute()

    assert "Total Sales: 1,000.00 LKR" in session.output


def test_monthly_branch_analysis_unknown_branch(make_session, add_sales):
    add_sales([["B001", "P001", "100", "2024-12-01"]])
    session = make_session()
    MonthlySalesAnalysisCommand(session.context, "B404").execute()

    assert "No sales data found for Branch ID B404." in session.output


def test_monthly_branch_analysis_bad_month_format(make_session):
    session = make_session()
    MonthlySalesAnalysisCommand(session.context, "B001", "12/2024").execute()

    assert "Invalid month" in session.text


def test_tc6_price_analysis(make_session, add_sales):
    add_sales(
        [
            ["B001", "P001", "100", "2024-12-01"],
            ["B001", "P001", "200", "2024-12-05"],
            ["B001", "P001", "600", "2024-12-06"],
            ["B001", "P002", "999", "2024-12-06"],
        ]
    )
    session = make_session()
    PriceAnalysisCommand(session.context, "P001").execute()

    assert "Average Price: 300.00 LKR" in session.output
    assert "Maximum Price: 600.00 LKR" in session.output
    assert "Minimum Price: 100.00 LKR" in session.output
    assert "Median Price: 200.00 LKR" in session.output


def test_price_analysis_no_data(make_session):
    session = make_session()
    PriceAnalysisCommand(session.context, "P001").execute()
    assert "No sales data found for Product ID P001." in session.output


def test_tc7_weekly_analysis_includes_whole_week_boundaries(make_session, add_sales):
    # "Today" is Wed 2024-12-11, so the week is Mon 9 Dec to Sun 15 Dec inclusive.
    add_sales(
        [
            ["B001", "P001", "1", "2024-12-08"],  # previous Sunday: excluded
            ["B001", "P001", "100", "2024-12-09"],  # Monday: included (regression)
            ["B001", "P001", "200", "2024-12-11"],  # today: included
            ["B001", "P001", "700", "2024-12-15"],  # Sunday: included
            ["B001", "P001", "1", "2024-12-16"],  # next Monday: excluded
        ]
    )
    session = make_session()
    WeeklySalesAnalysisCommand(session.context).execute()

    assert "Total Sales for the Week: 1,000.00 LKR" in session.output
    assert f"Average Daily Sales: {1000 / 7:,.2f} LKR" in session.output
    assert f"Average Sale Value: {1000 / 3:,.2f} LKR" in session.output


def test_weekly_analysis_with_no_sales_does_not_crash(make_session):
    session = make_session()
    WeeklySalesAnalysisCommand(session.context).execute()
    assert "Total Sales for the Week: 0.00 LKR" in session.output


def test_tc8_total_sales_amount(make_session, add_sales):
    add_sales([["B001", "P001", "100", "2023-12-01"], ["B002", "P002", "200.5", "2024-12-05"]])
    session = make_session()
    TotalSalesAmountAnalysisCommand(session.context).execute()

    assert "Total Sales Amount: 300.50 LKR" in session.output
    assert "Number of Sales: 2" in session.output


def test_all_branches_analysis(make_session, paths, add_sales):
    AddBranchCommand(make_session(["B002", "Second", "Kandy"]).context).execute()
    add_sales([["B001", "P001", "100", "2024-12-01"], ["B002", "P002", "200", "2024-12-05"]])
    session = make_session()
    AllBranchesMonthlySalesAnalysisCommand(session.context).execute()

    assert "Branch ID: B001, Total Sales: 100.00 LKR" in session.output
    assert "Branch ID: B002, Total Sales: 200.00 LKR" in session.output


def test_all_branches_analysis_survives_sale_for_unknown_branch(make_session, add_sales):
    """Regression: the old version raised KeyError for a branch missing from branch.csv."""
    add_sales([["B777", "P001", "50", "2024-12-01"]])
    session = make_session()
    AllBranchesMonthlySalesAnalysisCommand(session.context).execute()

    assert "Branch ID: B777, Total Sales: 50.00 LKR" in session.output
    assert "Branch ID: B001, Total Sales: 0.00 LKR" in session.output


def test_all_branches_analysis_month_filter(make_session, add_sales):
    add_sales([["B001", "P001", "100", "2024-11-01"], ["B001", "P001", "300", "2024-12-01"]])
    session = make_session()
    AllBranchesMonthlySalesAnalysisCommand(session.context, "2024-12").execute()

    assert "Branch ID: B001, Total Sales: 300.00 LKR" in session.output


def test_detailed_reports_show_product_ranking_trends_and_branch_comparison(
    make_session, add_sales
):
    add_sales(
        [
            ["B001", "P001", "100", "2024-12-01"],
            ["B001", "P002", "300", "2024-12-01"],
            ["B002", "P001", "200", "2024-12-02"],
        ]
    )

    product_session = make_session(["1", "B001", "2024-12-01", "2024-12-01"])
    DetailedSalesReportsCommand(product_session.context).execute()
    product_rows = [
        line
        for line in product_session.output
        if line.startswith(("1.", "2.")) and " - " in line
    ]
    assert "P002 - Sugar" in product_rows[0]
    assert "P001 - Rice" in product_rows[1]
    assert "300.00 LKR revenue" in product_session.text

    trend_session = make_session(["2", "month", "2024-12-01", "2024-12-31"])
    DetailedSalesReportsCommand(trend_session.context).execute()
    assert "2024-12: 600.00 LKR across 3 sales" in trend_session.output

    comparison_session = make_session(["3", "2024-12-01", "2024-12-31"])
    DetailedSalesReportsCommand(comparison_session.context).execute()
    first_rank = next(i for i, line in enumerate(comparison_session.output) if "B001" in line)
    second_rank = next(i for i, line in enumerate(comparison_session.output) if "B002" in line)
    assert first_rank < second_rank
    assert "B001 - Main Branch: 400.00 LKR" in comparison_session.output[first_rank]


def test_export_report_writes_filtered_total_csv_without_overwriting(
    make_session, add_sales, tmp_path
):
    add_sales(
        [
            ["B001", "P001", "100", "2024-11-30"],
            ["B001", "P001", "125.50", "2024-12-01"],
            ["B002", "P002", "200", "2024-12-02"],
            ["B001", "P001", "300", "2024-12-03"],
        ]
    )
    output = tmp_path / "reports" / "network.csv"
    session = make_session(["3", "2024-12-01", "2024-12-02", str(output)])

    ExportReportCommand(session.context).execute()

    with output.open(newline="", encoding="utf-8") as report:
        rows = list(csv.DictReader(report))
    assert rows == [
        {
            "Start Date": "2024-12-01",
            "End Date": "2024-12-02",
            "Transactions": "2",
            "Total Sales (LKR)": "325.50",
        }
    ]
    assert f"Report exported to {output}" in session.text


def test_export_report_supports_branch_product_and_all_branch_summaries(
    make_session, add_sales, tmp_path
):
    add_sales(
        [
            ["B001", "P001", "100", "2024-12-01"],
            ["B001", "P001", "300", "2024-12-02"],
        ]
    )
    branch_path = tmp_path / "branch.csv"
    branch_session = make_session(["1", "B001", "", "", str(branch_path)])
    ExportReportCommand(branch_session.context).execute()
    with branch_path.open(newline="", encoding="utf-8") as report:
        branch_rows = list(csv.DictReader(report))
    assert branch_rows[0]["Transactions"] == "2"
    assert branch_rows[0]["Total Sales (LKR)"] == "400.00"

    product_path = tmp_path / "product.csv"
    product_session = make_session(["2", "P001", "", "", str(product_path)])
    ExportReportCommand(product_session.context).execute()
    with product_path.open(newline="", encoding="utf-8") as report:
        product_rows = list(csv.DictReader(report))
    assert product_rows[0]["Median Sale (LKR)"] == "200.00"

    branches_path = tmp_path / "all-branches-report.csv"
    branches_session = make_session(["4", "", "", str(branches_path)])
    ExportReportCommand(branches_session.context).execute()
    with branches_path.open(newline="", encoding="utf-8") as report:
        branches_rows = list(csv.DictReader(report))
    assert branches_rows[0]["Branch ID"] == "B001"
    assert branches_rows[0]["Total Sales (LKR)"] == "400.00"


def test_export_report_refuses_to_overwrite_existing_file(make_session, tmp_path):
    output = tmp_path / "keep.csv"
    output.write_text("original data\n", encoding="utf-8")
    session = make_session(["3", "", "", str(output)])

    ExportReportCommand(session.context).execute()

    assert output.read_text(encoding="utf-8") == "original data\n"
    assert "Export failed" in session.text


def test_export_report_rejects_bad_date_range_without_creating_file(make_session, tmp_path):
    output = tmp_path / "invalid.csv"
    session = make_session(["3", "2024-12-31", "2024-12-01", str(output)])

    ExportReportCommand(session.context).execute()

    assert not output.exists()
    assert "Start date must be on or before end date" in session.text


def test_export_report_requires_csv_extension(make_session, tmp_path):
    output = tmp_path / "report.txt"
    session = make_session(["3", "", "", str(output)])

    ExportReportCommand(session.context).execute()

    assert not output.exists()
    assert ".csv extension" in session.text


def test_malformed_sales_rows_are_skipped(make_session, add_sales, caplog):
    add_sales(
        [
            ["B001", "P001", "100", "2024-12-01"],
            ["B001", "P001", "oops", "2024-12-01"],
            ["B001", "P001", "50", "not-a-date"],
            ["B001"],
        ]
    )
    session = make_session()
    TotalSalesAmountAnalysisCommand(session.context).execute()

    assert "Total Sales Amount: 100.00 LKR" in session.output
    assert caplog.text.count("Skipping malformed sales row") == 3


def test_legacy_us_date_format_is_accepted(make_session, add_sales):
    add_sales([["B001", "P001", "100", "12/09/2024"]])
    session = make_session()
    WeeklySalesAnalysisCommand(session.context).execute()
    assert "Total Sales for the Week: 100.00 LKR" in session.output


# ------------------------------------------------------------------- plots


@pytest.mark.parametrize(
    "command_factory, plot_name",
    [
        (lambda ctx: MonthlySalesAnalysisCommand(ctx, "B001"), "plot_branch_histogram"),
        (lambda ctx: PriceAnalysisCommand(ctx, "P001"), "plot_price_boxplot"),
        (lambda ctx: AllBranchesMonthlySalesAnalysisCommand(ctx), "plot_branch_totals"),
    ],
)
def test_charts_are_drawn_only_when_enabled(
    monkeypatch, make_session, add_sales, command_factory, plot_name
):
    calls = []
    monkeypatch.setattr(plots, plot_name, lambda *args, **kwargs: calls.append(plot_name))
    add_sales([["B001", "P001", "100", "2024-12-01"]])

    session = make_session()
    command_factory(session.context).execute()
    assert calls == []  # show_plots is False in the fixture

    session.context.show_plots = True
    command_factory(session.context).execute()
    assert calls == [plot_name]


def test_plot_functions_render_without_error(add_sales):
    """Draw each chart on the non-interactive Agg backend to catch plotting bugs."""
    import matplotlib

    matplotlib.use("Agg")
    from sampath_sales.analysis import BranchSalesSummary, PriceSummary

    plots.plot_branch_histogram(BranchSalesSummary("B001", None, [1.0, 2.0, 3.0]))
    plots.plot_price_boxplot(PriceSummary("P001", [1.0, 2.0, 3.0]))
    plots.plot_branch_totals({"B001": 3.0, "B002": 0.0}, "2024-12")
