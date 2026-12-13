import json

import duckdb
import pytest

from src.tools import run_sql


@pytest.fixture
def db(tmp_path):
    path = str(tmp_path / "t.duckdb")
    with duckdb.connect(path) as con:
        con.execute("create table t as select range as id from range(500)")
    return path


def test_select_works(db):
    result = run_sql("select count(*) as n from t", db)
    assert result["rows"] == [[500]]
    json.dumps(result)


def test_row_limit(db):
    result = run_sql("select * from t", db)
    assert result["row_count"] == 100 and result["truncated"] is True


def test_exactly_the_limit_is_not_truncated(db):
    assert run_sql("select * from t limit 100", db)["truncated"] is False


@pytest.mark.parametrize("query", [
    "drop table t",
    "delete from t",
    "create temp table x as select 1",
    "select 1; drop table t",
    "",
    "selec nonsense",
])
def test_bad_queries_are_rejected(db, query):
    assert "error" in run_sql(query, db)


def test_cannot_read_other_files(db, tmp_path):
    secret = tmp_path / "secret.csv"
    secret.write_text("password\nhunter2\n")
    assert "error" in run_sql(f"select * from read_csv('{secret.as_posix()}')", db)


def test_cannot_write_files(db, tmp_path):
    out = tmp_path / "leak.csv"
    assert "error" in run_sql(f"copy t to '{out.as_posix()}'", db)
    assert not out.exists()


def test_slow_query_times_out(db):
    slow = "select count(*) from range(100000) a, range(100000) b where a.range + b.range = -1"
    assert "error" in run_sql(slow, db, timeout_s=0.5)
