"""Data audit and CSV backup tests."""

from __future__ import annotations

import csv

import pytest

from sampath_sales.maintenance import (
    audit_data,
    create_backup,
    preview_csv_backup,
    restore_csv_backup,
)


def test_audit_reports_clean_sample_data(paths):
    report = audit_data(paths)

    assert report.rows_scanned == 4
    assert report.issue_count == 0
    assert report.issues == []
    assert not report.details_truncated


def test_audit_detects_missing_or_incorrect_csv_headers(paths):
    paths.branches.write_text("Wrong,Header\nB001,Name\n", encoding="utf-8")

    report = audit_data(paths)

    assert any(
        issue.file_name == "branches.csv" and issue.row_number == 1 and "invalid header" in issue.message
        for issue in report.issues
    )


def test_audit_finds_duplicate_ids_malformed_sales_and_unknown_references(paths):
    with paths.branches.open("a", newline="", encoding="utf-8") as file:
        csv.writer(file).writerow(["B001", "Duplicate", "Colombo"])
    with paths.products.open("a", newline="", encoding="utf-8") as file:
        csv.writer(file).writerow(["P001", "Duplicate"])
    with paths.users.open("a", newline="", encoding="utf-8") as file:
        csv.writer(file).writerow(["legacy", "old-hash"])
        csv.writer(file).writerow(["odd-role", "hash", "superuser"])
    with paths.sales.open("a", newline="", encoding="utf-8") as file:
        csv.writer(file).writerows(
            [
                ["B999", "P999", "25", "2024-12-01"],
                ["B001", "P001", "nan", "2024-12-01"],
            ]
        )

    report = audit_data(paths)
    messages = [issue.message for issue in report.issues]

    assert report.issue_count >= 6
    assert any("duplicate Branch ID" in message for message in messages)
    assert any("duplicate Product ID" in message for message in messages)
    assert any("defaults to 'staff'" in message for message in messages)
    assert any("unknown Branch ID" in message for message in messages)
    assert any("unknown Product ID" in message for message in messages)
    assert any("finite positive number" in message for message in messages)


def test_audit_caps_detail_output_for_large_issue_sets(paths):
    with paths.products.open("a", newline="", encoding="utf-8") as file:
        csv.writer(file).writerows([["P001", "Dup"] for _ in range(5)])

    report = audit_data(paths, max_details=2)

    assert report.issue_count == 5
    assert len(report.issues) == 2
    assert report.details_truncated


def test_backup_copies_all_csv_files_without_touching_sources(paths, tmp_path):
    source_contents = {
        path.name: path.read_bytes()
        for path in (paths.users, paths.branches, paths.products, paths.sales)
    }

    backup = create_backup(paths, tmp_path / "backups")

    assert backup.is_dir()
    assert backup.name.startswith("backup-")
    assert {path.name for path in backup.iterdir()} == set(source_contents)
    for file_name, content in source_contents.items():
        assert (backup / file_name).read_bytes() == content
        assert (tmp_path / "backups" / file_name).exists() is False
    assert {
        path.name: path.read_bytes()
        for path in (paths.users, paths.branches, paths.products, paths.sales)
    } == source_contents


def test_backup_preview_and_restore_recover_original_csv_files(paths, tmp_path):
    backup = create_backup(paths, tmp_path / "backups")
    original = {file.name: file.read_bytes() for file in backup.iterdir()}
    paths.sales.write_text("corrupt\\n", encoding="utf-8")
    preview = preview_csv_backup(backup)
    assert preview.issue_count == 0
    restored_report = restore_csv_backup(paths, backup)
    assert restored_report.issue_count == 0
    assert {name: (paths.directory / name).read_bytes() for name in original} == original


def test_backup_preview_rejects_bad_headers_and_row_shapes(paths, tmp_path):
    backup = create_backup(paths, tmp_path / "backups")
    (backup / "sales.csv").write_text("bad,header\\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Invalid header"):
        preview_csv_backup(backup)


def test_backup_requires_all_data_files(paths, tmp_path):
    paths.products.unlink()
    with pytest.raises(FileNotFoundError, match="products.csv"):
        create_backup(paths, tmp_path / "backups")
    assert not (tmp_path / "backups").exists()
