"""CSV export keeps the SQL guardrails and stays inside its folder."""
import csv

import pytest

from src import export


@pytest.fixture(autouse=True)
def temp_folder(tmp_path, monkeypatch):
    monkeypatch.setattr(export, "EXPORT_DIR", tmp_path / "exports")


def test_saves_header_and_rows():
    result = export.export_csv("select 1 as a, 'x' as b", "ok")
    with open(result["saved_to"], newline="", encoding="utf-8") as file:
        assert list(csv.reader(file)) == [["a", "b"], ["1", "x"]]


def test_row_cap():
    result = export.export_csv("select * from range(6000)", "big")
    assert result["row_count"] == export.MAX_EXPORT_ROWS and result["truncated"]


@pytest.mark.parametrize("name", ["../escape", "a/b", "a\\b", "report.csv", ""])
def test_bad_filenames_are_refused(name):
    assert "error" in export.export_csv("select 1", name)
    assert not export.EXPORT_DIR.exists()


@pytest.mark.parametrize("query", ["delete from fct_orders", "select 1 where false"])
def test_bad_or_empty_queries_save_nothing(query):
    assert "error" in export.export_csv(query, "x")
    assert not export.EXPORT_DIR.exists()
