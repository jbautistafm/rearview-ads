"""DuckDB connection helpers shared by the pipeline, notebooks and the web app."""
from pathlib import Path

import duckdb


def get_connection(db_path: str | Path, read_only: bool = False) -> duckdb.DuckDBPyConnection:
    """Open a connection to the project's DuckDB database.

    Args:
        db_path: Path to the .duckdb file. Created if it does not exist (unless read_only).
        read_only: Open in read-only mode, used by the web app and the agent.

    Returns:
        An open DuckDB connection.
    """
    db_path = Path(db_path)
    if not read_only:
        db_path.parent.mkdir(parents=True, exist_ok=True)
    return duckdb.connect(str(db_path), read_only=read_only)


def run_sql_file(con: duckdb.DuckDBPyConnection, path: str | Path) -> None:
    """Execute every statement in a .sql file.

    Args:
        con: Open DuckDB connection.
        path: Path to the SQL file.
    """
    con.execute(Path(path).read_text(encoding="utf-8"))
