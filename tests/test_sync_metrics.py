"""The sheet sync must reject bad rows. No Google access needed."""
import pytest

from scripts.sync_metrics import COLUMNS, to_metrics

GOOD = ["order_count", "Number of orders.", "select count(*) from fct_orders", "Eric"]


def test_good_row_and_missing_owner():
    rows = [COLUMNS, GOOD, [], ["n2", "d", "select 1"]]
    assert [m["name"] for m in to_metrics(rows)] == ["order_count", "n2"]
    assert to_metrics(rows)[1]["owner"] == ""


@pytest.mark.parametrize("row", [
    ["bad", "d", "delete from fct_orders", "x"],
    ["bad", "d", "select * from nope", "x"],
    ["bad", "", "select 1", "x"],
])
def test_bad_rows_are_rejected(row):
    with pytest.raises(ValueError):
        to_metrics([COLUMNS, row])


def test_duplicates_and_wrong_header_are_rejected():
    with pytest.raises(ValueError):
        to_metrics([COLUMNS, GOOD, GOOD])
    with pytest.raises(ValueError):
        to_metrics([["a", "b"], GOOD])
