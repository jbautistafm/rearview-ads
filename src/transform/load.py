"""Load raw files into DuckDB: create the schema and fill the tables.

Runs sql/01_schema.sql and sql/02_staging.sql through src.db, then inserts
dimensions from config.yaml (brands, pages) and facts from data/raw.
Idempotent: re-running does not duplicate ads (upsert on ad_id).

Status: skeleton, implemented in week 3.
"""

def create_schema(con):
    """Run sql/01_schema.sql."""
    raise NotImplementedError

def load_brands(con, cfg):
    """Fill dim_brand and dim_page from config.yaml."""
    raise NotImplementedError

def load_raw_ads(con, raw_dir):
    """Read every raw Meta JSON file and upsert into fact_ad and audience tables."""
    raise NotImplementedError

def load_trends(con, raw_dir):
    """Load Google Trends CSVs into fact_search_interest."""
    raise NotImplementedError

def main():
    """CLI entry point: python -m src.transform.load"""
    raise NotImplementedError
