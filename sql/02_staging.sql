-- 02_staging.sql: flatten the raw Meta JSON and load the star schema.
--
-- Runs after src/transform/load.py has:
--   1. created the tables (01_schema.sql),
--   2. filled dim_brand and dim_page from config.yaml,
--   3. read every data/raw/*.json file into the table raw_ads (one row per ad and file).
--
-- Rules applied here (see docs/data_quality.md and docs/decisions.md):
--   * Only ads from the official page_ids in dim_page are kept.
--   * An ad downloaded in several files keeps the row of the newest file.
--   * Dates arrive as YYYY-MM-DD (already the delivery day), so they are cast to DATE.
--   * A creative is the same brand + normalised text + normalised title.

-- 1. Staging: one typed row per ad ------------------------------------------------

CREATE OR REPLACE TABLE stg_ads AS
WITH typed AS (
    SELECT
        r.id                                         AS ad_id,
        r.page_id,
        r.page_name,
        TRY_CAST(r.ad_creation_time AS DATE)         AS created_date,
        CAST(r.ad_delivery_start_time AS DATE)       AS start_date,
        TRY_CAST(r.ad_delivery_stop_time AS DATE)    AS stop_date,
        r.ad_creative_bodies[1]                      AS body,
        COALESCE(len(r.ad_creative_bodies), 0)       AS n_body_versions,
        r.ad_creative_link_titles[1]                 AS title,
        r.ad_creative_link_descriptions[1]           AS link_description,
        r.ad_creative_link_captions[1]               AS link_caption,
        r.publisher_platforms                        AS platforms,
        r.languages,
        r.eu_total_reach,
        TRY_CAST(r.target_ages[1] AS INTEGER)        AS target_age_min,
        TRY_CAST(r.target_ages[2] AS INTEGER)        AS target_age_max,
        r.target_gender,
        r.beneficiary_payers[1].payer                AS payer,
        r.beneficiary_payers[1].beneficiary          AS beneficiary,
        r.target_locations,
        r.age_country_gender_reach_breakdown         AS reach_breakdown,
        regexp_extract(r.filename, '([^/\\]+)$', 1)  AS source_file,
        strptime(regexp_extract(r.filename, '(\d{8}_\d{6})\.json$', 1),
                 '%Y%m%d_%H%M%S')                    AS extracted_at
    FROM raw_ads AS r
),
official AS (
    -- Semi-join: drop any ad whose page is not an official brand page.
    SELECT t.*, p.brand_id
    FROM typed AS t
    JOIN dim_page AS p USING (page_id)
),
normalised AS (
    -- Lowercase, remove links and collapse spaces, so small edits do not split a creative.
    SELECT
        *,
        lower(trim(regexp_replace(regexp_replace(COALESCE(body, ''),
            'https?://\S+', '', 'g'), '\s+', ' ', 'g')))  AS norm_body,
        lower(trim(regexp_replace(COALESCE(title, ''),
            '\s+', ' ', 'g')))                           AS norm_title
    FROM official
)
SELECT
    *,
    md5(brand_id::VARCHAR || '|' || norm_body || '|' || norm_title) AS creative_id
FROM normalised
-- Window function: when an ad is in several files, keep the newest download.
QUALIFY row_number() OVER (PARTITION BY ad_id ORDER BY extracted_at DESC) = 1;

-- 2. Page names, taken from the newest ad of each page ----------------------------

UPDATE dim_page
SET page_name = latest.page_name
FROM (
    SELECT page_id, arg_max(page_name, extracted_at) AS page_name
    FROM stg_ads
    GROUP BY page_id
) AS latest
WHERE dim_page.page_id = latest.page_id;

-- 3. Unique creatives -------------------------------------------------------------

INSERT INTO dim_creative
SELECT
    creative_id,
    any_value(brand_id)          AS brand_id,
    arg_min(body, start_date)    AS body,
    arg_min(title, start_date)   AS title,
    bool_and(norm_body = '')     AS body_is_empty,
    count(*)                     AS n_ads,
    min(start_date)              AS first_start,
    max(start_date)              AS last_start
FROM stg_ads
GROUP BY creative_id;

-- 4. Ads --------------------------------------------------------------------------

INSERT INTO fact_ad
SELECT
    ad_id,
    page_id,
    brand_id,
    creative_id,
    created_date,
    start_date,
    stop_date,
    stop_date IS NULL                                        AS is_active,
    body,
    n_body_versions,
    title,
    link_description,
    link_caption,
    platforms,
    languages,
    eu_total_reach,
    target_age_min,
    target_age_max,
    target_gender,
    payer,
    beneficiary,
    'https://www.facebook.com/ads/library/?id=' || ad_id     AS ad_library_url,
    source_file,
    extracted_at
FROM stg_ads;

-- 5. Targeting locations: one row per location (UNNEST a list of structs) ---------

INSERT INTO ad_target_location
SELECT
    ad_id,
    loc.name,
    lower(loc.type),
    loc.excluded,
    loc.num_obfuscated
FROM (
    SELECT ad_id, unnest(target_locations) AS loc
    FROM stg_ads
);

-- 6. Reach by country, age and gender: two UNNESTs, then UNPIVOT the genders -----

INSERT INTO ad_audience_reach
WITH by_country AS (
    SELECT ad_id, unnest(reach_breakdown) AS c
    FROM stg_ads
),
by_age AS (
    SELECT ad_id, c.country AS country, unnest(c.age_gender_breakdowns) AS a
    FROM by_country
),
wide AS (
    SELECT
        ad_id,
        country,
        a.age_range  AS age_range,
        a.male       AS male,
        a.female     AS female,
        a."unknown"  AS "unknown"
    FROM by_age
)
SELECT ad_id, country, age_range, gender, reach
FROM wide
UNPIVOT (reach FOR gender IN (male, female, "unknown"));
