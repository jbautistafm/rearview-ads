"""Tests for DuckDB helpers."""
import duckdb
import pytest

from src.db import get_connection, run_sql_file


def test_run_sql_file_creates_table(tmp_path):
    sql = tmp_path / "init.sql"
    sql.write_text("CREATE TABLE t(x INT); INSERT INTO t VALUES (1);", encoding="utf-8")
    con = get_connection(tmp_path / "test.duckdb")
    run_sql_file(con, sql)
    assert con.execute("SELECT count(*) FROM t").fetchall()[0][0] == 1
    con.close()


def test_read_only_blocks_writes(tmp_path):
    db = tmp_path / "test.duckdb"
    con = get_connection(db)
    con.execute("CREATE TABLE t(x INT)")
    con.close()
    ro = get_connection(db, read_only=True)
    with pytest.raises(duckdb.Error):
        ro.execute("INSERT INTO t VALUES (1)")
    ro.close()
