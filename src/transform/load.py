"""Load raw files into DuckDB: create the schema and fill the tables.

Steps (run them all with ``python -m src.transform.load``):
    1. create_schema   -> sql/01_schema.sql (drops and recreates the core tables)
    2. load_brands     -> dim_brand and dim_page from config.yaml
    3. read_raw_ads    -> every data/raw/*.json into the table raw_ads
    4. load_raw_ads    -> sql/02_staging.sql flattens raw_ads into the star schema

The database is rebuilt from data/raw on every run, so running it twice gives
the same result (idempotent) and never duplicates ads.
"""
from pathlib import Path

import duckdb

from src.config import PROJECT_ROOT, load_config
from src.db import get_connection, run_sql_file
from src.extract.meta_ads import slugify

SQL_DIR = PROJECT_ROOT / "sql"

# Types of the raw Meta fields. Declaring them (instead of letting DuckDB guess)
# means a file where a field never appears still loads with the same columns.
RAW_COLUMNS = {
    "id": "VARCHAR",
    "page_id": "VARCHAR",
    "page_name": "VARCHAR",
    "ad_creation_time": "VARCHAR",
    "ad_creative_bodies": "VARCHAR[]",
    "ad_creative_link_titles": "VARCHAR[]",
    "ad_creative_link_descriptions": "VARCHAR[]",
    "ad_creative_link_captions": "VARCHAR[]",
    "ad_delivery_start_time": "VARCHAR",
    "ad_delivery_stop_time": "VARCHAR",
    "ad_snapshot_url": "VARCHAR",
    "publisher_platforms": "VARCHAR[]",
    "languages": "VARCHAR[]",
    "eu_total_reach": "BIGINT",
    "target_ages": "VARCHAR[]",
    "target_gender": "VARCHAR",
    "target_locations": (
        "STRUCT(name VARCHAR, num_obfuscated INTEGER, type VARCHAR, excluded BOOLEAN)[]"
    ),
    "age_country_gender_reach_breakdown": (
        "STRUCT(country VARCHAR, age_gender_breakdowns "
        'STRUCT(age_range VARCHAR, male BIGINT, female BIGINT, "unknown" BIGINT)[])[]'
    ),
    "beneficiary_payers": 'STRUCT(payer VARCHAR, beneficiary VARCHAR, "current" BOOLEAN)[]',
}

CORE_TABLES = [
    "dim_brand",
    "dim_page",
    "dim_creative",
    "fact_ad",
    "ad_target_location",
    "ad_audience_reach",
]


def create_schema(con: duckdb.DuckDBPyConnection, sql_dir: str | Path = SQL_DIR) -> None:
    """Drop and recreate the core tables by running sql/01_schema.sql.

    Args:
        con: Open DuckDB connection.
        sql_dir: Folder that holds 01_schema.sql.
    """
    run_sql_file(con, Path(sql_dir) / "01_schema.sql")


def load_brands(con: duckdb.DuckDBPyConnection, brands: list[dict]) -> int:
    """Fill dim_brand and dim_page from the ``brands`` list of config.yaml.

    brand_id is the brand's position in the list (1, 2, 3...), so it stays the
    same between runs as long as the list order does not change.

    Args:
        con: Open DuckDB connection with the schema already created.
        brands: ``cfg["brands"]``, one dict per brand with name, origin, tier,
            page_ids and country_page.

    Returns:
        Number of pages inserted.
    """
    brand_rows, page_rows = [], []
    for brand_id, b in enumerate(brands, start=1):
        brand_rows.append((brand_id, b["name"], slugify(b["name"]), b["origin"], b["tier"]))
        for page_id in b["page_ids"]:
            page_rows.append((str(page_id), brand_id, None, b["country_page"]))
    con.executemany("INSERT INTO dim_brand VALUES (?, ?, ?, ?, ?)", brand_rows)
    con.executemany("INSERT INTO dim_page VALUES (?, ?, ?, ?)", page_rows)
    return len(page_rows)


def _columns_sql(columns: dict[str, str]) -> str:
    """Write a dict of column types as a DuckDB struct literal for read_json."""
    return "{" + ", ".join(f"'{name}': '{dtype}'" for name, dtype in columns.items()) + "}"


def read_raw_ads(con: duckdb.DuckDBPyConnection, raw_dir: str | Path) -> int:
    """Read every JSON file in raw_dir into the table raw_ads.

    Each file is a JSON array of ads, as saved by src.extract.meta_ads. The
    column ``filename`` records which file each row came from.

    Args:
        con: Open DuckDB connection.
        raw_dir: Folder with the raw files (data/raw).

    Returns:
        Number of rows read (an ad downloaded twice counts twice).

    Raises:
        FileNotFoundError: If raw_dir has no .json files.
    """
    raw_dir = Path(raw_dir)
    if not any(raw_dir.glob("*.json")):
        raise FileNotFoundError(f"No .json files in {raw_dir}")
    pattern = (raw_dir / "*.json").as_posix()
    con.execute(
        f"""
        CREATE OR REPLACE TABLE raw_ads AS
        SELECT *
        FROM read_json('{pattern}', format = 'array', filename = true,
                       columns = {_columns_sql(RAW_COLUMNS)})
        """
    )
    return con.execute("SELECT count(*) FROM raw_ads").fetchall()[0][0]


def load_raw_ads(con: duckdb.DuckDBPyConnection, sql_dir: str | Path = SQL_DIR) -> None:
    """Flatten raw_ads into the star schema by running sql/02_staging.sql.

    Needs create_schema, load_brands and read_raw_ads to have run first.

    Args:
        con: Open DuckDB connection.
        sql_dir: Folder that holds 02_staging.sql.
    """
    run_sql_file(con, Path(sql_dir) / "02_staging.sql")


def count_rows(con: duckdb.DuckDBPyConnection, tables: list[str] = CORE_TABLES) -> dict[str, int]:
    """Count the rows of each table.

    Args:
        con: Open DuckDB connection.
        tables: Table names to count.

    Returns:
        dict of table name -> number of rows.
    """
    return {t: con.execute(f"SELECT count(*) FROM {t}").fetchall()[0][0] for t in tables}


def find_redundant_files(con: duckdb.DuckDBPyConnection) -> list[str]:
    """List raw files whose ads all appear again in a newer file of the same brand.

    Those files add nothing to the database (for example the one-page test
    downloads), so they can be deleted. A monthly download that still holds ads
    the API no longer returns is not redundant and is never listed.

    Args:
        con: Open DuckDB connection where read_raw_ads has run.

    Returns:
        File names, sorted.
    """
    query = r"""
        WITH files AS (
            SELECT DISTINCT
                filename,
                regexp_extract(filename, '([^/\\]+)$', 1)                  AS file,
                regexp_extract(filename, '([a-z0-9_]+)_\d{8}_\d{6}\.json$', 1) AS brand,
                regexp_extract(filename, '(\d{8}_\d{6})\.json$', 1)       AS stamp
            FROM raw_ads
        ),
        ads AS (
            SELECT f.file, f.brand, f.stamp, r.id
            FROM raw_ads AS r
            JOIN files AS f USING (filename)
        )
        SELECT a.file
        FROM ads AS a
        GROUP BY a.file
        HAVING bool_and(EXISTS (
            SELECT 1
            FROM ads AS newer
            WHERE newer.brand = a.brand
              AND newer.stamp > a.stamp
              AND newer.id = a.id
        ))
        ORDER BY a.file
    """
    return [row[0] for row in con.execute(query).fetchall()]


def load_trends(con, raw_dir):
    """Load Google Trends CSVs into fact_search_interest (later week)."""
    raise NotImplementedError


def run(con: duckdb.DuckDBPyConnection, cfg: dict, raw_dir: str | Path) -> dict[str, int]:
    """Run the four load steps in order and return the row counts.

    Args:
        con: Open DuckDB connection.
        cfg: Full config dict.
        raw_dir: Folder with the raw JSON files.

    Returns:
        dict of table name -> number of rows, plus ``raw_rows``.
    """
    create_schema(con)
    load_brands(con, cfg["brands"])
    raw_rows = read_raw_ads(con, raw_dir)
    load_raw_ads(con)
    return {"raw_rows": raw_rows, **count_rows(con)}


def main():
    """CLI entry point: python -m src.transform.load"""
    cfg = load_config()
    con = get_connection(PROJECT_ROOT / cfg["paths"]["db"])
    counts = run(con, cfg, PROJECT_ROOT / cfg["paths"]["raw"])
    for table, n in counts.items():
        print(f"{table:<20}{n:>10,}")
    redundant = find_redundant_files(con)
    if redundant:
        print(f"\n{len(redundant)} raw files are fully repeated in newer files and can be deleted:")
        for name in redundant:
            print(f"  {name}")
    con.close()


if __name__ == "__main__":
    main()
