"""Tests for src/transform/load.py on a small fake data/raw folder and an in-memory DuckDB."""
import json

import duckdb
import pytest

from src.transform.load import (
    count_rows,
    create_schema,
    find_redundant_files,
    load_brands,
    load_raw_ads,
    read_raw_ads,
)

BRANDS = [
    {"name": "BYD", "origin": "china", "tier": "mainstream", "page_ids": [111], "country_page": True},
    {"name": "Tesla", "origin": "usa", "tier": "premium", "page_ids": [222], "country_page": False},
]


def make_ad(ad_id, page_id="111", body="Hola", title="Título", stop="2026-12-10"):
    """Build a fake ad with the same shape as the Meta API."""
    return {
        "id": ad_id,
        "page_id": page_id,
        "page_name": "BYD España",
        "ad_creation_time": "2026-12-01",
        "ad_creative_bodies": [body],
        "ad_creative_link_titles": [title],
        "ad_delivery_start_time": "2026-12-01",
        "ad_delivery_stop_time": stop,
        "publisher_platforms": ["facebook", "instagram"],
        "eu_total_reach": 1000,
        "target_ages": ["25", "65"],
        "target_gender": "All",
        "target_locations": [
            {"name": "España", "num_obfuscated": 0, "type": "countries", "excluded": False}
        ],
        "age_country_gender_reach_breakdown": [
            {
                "country": "ES",
                "age_gender_breakdowns": [{"age_range": "25-34", "male": 10, "female": 5}],
            }
        ],
        "beneficiary_payers": [{"payer": "BYD EU", "beneficiary": "BYD EU", "current": True}],
    }


def write_raw(folder, name, ads):
    (folder / name).write_text(json.dumps(ads), encoding="utf-8")


@pytest.fixture
def loaded(tmp_path):
    """A database loaded from two files: an old test download and a newer full one."""
    write_raw(tmp_path, "byd_20261217_165439.json", [make_ad("1", stop=None)])
    write_raw(
        tmp_path,
        "byd_20261217_170008.json",
        [
            make_ad("1"),                                  # same ad, now stopped
            make_ad("2", body="hola  https://byd.es"),     # same creative as ad 1 once normalised
            make_ad("3", body="Otro mensaje"),
            make_ad("4", page_id="999"),                   # not an official page
        ],
    )
    con = duckdb.connect()
    create_schema(con)
    load_brands(con, BRANDS)
    read_raw_ads(con, tmp_path)
    load_raw_ads(con)
    yield con
    con.close()


def test_brands_and_pages(loaded):
    counts = count_rows(loaded, ["dim_brand", "dim_page"])
    assert counts == {"dim_brand": 2, "dim_page": 2}


def test_unofficial_page_dropped_and_no_duplicates(loaded):
    ids = [r[0] for r in loaded.execute("SELECT ad_id FROM fact_ad ORDER BY ad_id").fetchall()]
    assert ids == ["1", "2", "3"]


def test_newest_file_wins(loaded):
    row = loaded.execute("SELECT is_active, stop_date::VARCHAR FROM fact_ad WHERE ad_id = '1'").fetchall()[0]
    assert row == (False, "2026-12-10")


def test_creatives_grouped_after_normalising(loaded):
    rows = loaded.execute("SELECT n_ads FROM dim_creative ORDER BY n_ads DESC").fetchall()
    assert rows == [(2,), (1,)]


def test_audience_tables_flattened(loaded):
    assert loaded.execute("SELECT count(*) FROM ad_target_location").fetchall()[0][0] == 3
    # 3 ads x 1 age range x 2 genders (unknown is missing, so it is skipped)
    assert loaded.execute("SELECT count(*) FROM ad_audience_reach").fetchall()[0][0] == 6


def test_redundant_file_detected(loaded):
    assert find_redundant_files(loaded) == ["byd_20261217_165439.json"]


def test_reload_is_idempotent(loaded, tmp_path):
    before = count_rows(loaded)
    create_schema(loaded)
    load_brands(loaded, BRANDS)
    read_raw_ads(loaded, tmp_path)
    load_raw_ads(loaded)
    assert count_rows(loaded) == before


def test_empty_folder_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        read_raw_ads(duckdb.connect(), tmp_path)
