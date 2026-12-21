-- 01_schema.sql: DDL for the Rearview Ads core tables (DuckDB).
--
-- The core tables are rebuilt from data/raw on every load: the raw JSON files are
-- the source of truth and this database is derived from them. That is why the
-- script drops the tables first (children before parents, because of the foreign keys).
-- Enrichment tables (LLM tags, model scores) are created in later weeks, keyed on
-- creative_id or ad_id without foreign keys, so a reload never deletes them.
--
-- Star schema (see docs/erd.md):
--   dim_brand  1-n  dim_page  1-n  fact_ad  n-1  dim_creative
--   fact_ad    1-n  ad_target_location, ad_audience_reach

DROP TABLE IF EXISTS ad_audience_reach;
DROP TABLE IF EXISTS ad_target_location;
DROP TABLE IF EXISTS fact_ad;
DROP TABLE IF EXISTS dim_creative;
DROP TABLE IF EXISTS dim_page;
DROP TABLE IF EXISTS dim_brand;

-- One row per brand, from config.yaml.
CREATE TABLE dim_brand (
    brand_id    INTEGER PRIMARY KEY,
    brand_name  VARCHAR NOT NULL UNIQUE,
    brand_slug  VARCHAR NOT NULL UNIQUE,   -- same label as the raw file names, e.g. omoda_jaecoo
    origin      VARCHAR NOT NULL,          -- china, europe, japan, korea, usa
    tier        VARCHAR NOT NULL           -- mainstream, premium
);

-- One row per official Facebook page, from config.yaml. page_name comes from the ads.
CREATE TABLE dim_page (
    page_id          VARCHAR PRIMARY KEY,  -- Meta ids are kept as text: they are labels, not numbers
    brand_id         INTEGER NOT NULL REFERENCES dim_brand (brand_id),
    page_name        VARCHAR,
    is_country_page  BOOLEAN NOT NULL      -- false = global page (Tesla, Lynk & Co)
);

-- One row per unique creative: same brand + same normalised text + same title.
-- The same message is reused in ~3.5 ads on average (different targeting, A/B tests).
CREATE TABLE dim_creative (
    creative_id    VARCHAR PRIMARY KEY,    -- md5(brand_id | normalised body | normalised title)
    brand_id       INTEGER NOT NULL REFERENCES dim_brand (brand_id),
    body           VARCHAR,                -- first ad's original text, as a readable example
    title          VARCHAR,
    body_is_empty  BOOLEAN NOT NULL,
    n_ads          INTEGER NOT NULL,
    first_start    DATE NOT NULL,
    last_start     DATE NOT NULL
);

-- One row per ad (ad_id). The grain of every activity and lifespan analysis.
CREATE TABLE fact_ad (
    ad_id                VARCHAR PRIMARY KEY,
    page_id              VARCHAR NOT NULL REFERENCES dim_page (page_id),
    brand_id             INTEGER NOT NULL REFERENCES dim_brand (brand_id),
    creative_id          VARCHAR NOT NULL REFERENCES dim_creative (creative_id),
    created_date         DATE,
    start_date           DATE NOT NULL,
    stop_date            DATE,             -- NULL = still active when extracted
    is_active            BOOLEAN NOT NULL,
    body                 VARCHAR,          -- first version of the text
    n_body_versions      INTEGER NOT NULL, -- dynamic creatives carry several texts
    title                VARCHAR,
    link_description     VARCHAR,
    link_caption         VARCHAR,
    platforms            VARCHAR[],        -- facebook, instagram, messenger...
    languages            VARCHAR[],
    eu_total_reach       BIGINT,
    target_age_min       INTEGER,
    target_age_max       INTEGER,          -- 65 means 65+
    target_gender        VARCHAR,          -- All, Men, Women
    payer                VARCHAR,
    beneficiary          VARCHAR,
    ad_library_url       VARCHAR,          -- public link, no token needed
    source_file          VARCHAR NOT NULL, -- raw file the row came from (lineage)
    extracted_at         TIMESTAMP NOT NULL
);

-- Targeting: one row per location included or excluded by an ad.
CREATE TABLE ad_target_location (
    ad_id           VARCHAR NOT NULL REFERENCES fact_ad (ad_id),
    location_name   VARCHAR NOT NULL,
    location_type   VARCHAR NOT NULL,      -- countries, regions, province, city, zips...
    is_excluded     BOOLEAN NOT NULL,
    num_obfuscated  INTEGER
);

-- Reach: one row per ad, country, age range and gender (EU reach breakdown).
CREATE TABLE ad_audience_reach (
    ad_id      VARCHAR NOT NULL REFERENCES fact_ad (ad_id),
    country    VARCHAR NOT NULL,
    age_range  VARCHAR NOT NULL,           -- 18-24, 25-34, ..., 65+
    gender     VARCHAR NOT NULL,           -- male, female, unknown
    reach      BIGINT NOT NULL,
    PRIMARY KEY (ad_id, country, age_range, gender)
);
