# Modelo de datos

Esquema en estrella en DuckDB (`data/rearview.duckdb`). Se reconstruye entero desde `data/raw` con `python -m src.transform.load`: los JSON en bruto son la fuente de verdad. DDL en `sql/01_schema.sql`, carga en `sql/02_staging.sql`.

```mermaid
erDiagram
    dim_brand ||--o{ dim_page : has
    dim_brand ||--o{ dim_creative : owns
    dim_page ||--o{ fact_ad : publishes
    dim_creative ||--o{ fact_ad : "reused in"
    fact_ad ||--o{ ad_target_location : targets
    fact_ad ||--o{ ad_audience_reach : reaches

    dim_brand {
        int brand_id PK
        varchar brand_name
        varchar brand_slug
        varchar origin
        varchar tier
    }
    dim_page {
        varchar page_id PK
        int brand_id FK
        varchar page_name
        bool is_country_page
    }
    dim_creative {
        varchar creative_id PK
        int brand_id FK
        varchar body
        varchar title
        bool body_is_empty
        int n_ads
        date first_start
        date last_start
    }
    fact_ad {
        varchar ad_id PK
        varchar page_id FK
        int brand_id FK
        varchar creative_id FK
        date start_date
        date stop_date
        bool is_active
        bigint eu_total_reach
        int target_age_min
        int target_age_max
        varchar target_gender
        varchar_list platforms
        varchar source_file
        timestamp extracted_at
    }
    ad_target_location {
        varchar ad_id FK
        varchar location_name
        varchar location_type
        bool is_excluded
    }
    ad_audience_reach {
        varchar ad_id PK
        varchar country PK
        varchar age_range PK
        varchar gender PK
        bigint reach
    }
```

| Tabla | Grano | Filas (17/12/2026) |
|---|---|---|
| `dim_brand` | una marca | 22 |
| `dim_page` | una página oficial de Facebook | 22 |
| `dim_creative` | un mensaje único (marca + texto + título normalizados) | 5.901 |
| `fact_ad` | un anuncio (`ad_id`) | 24.924 |
| `ad_target_location` | un lugar incluido o excluido por un anuncio | 108.936 |
| `ad_audience_reach` | anuncio × país × edad × género | 409.018 |

Tablas que llegan en semanas posteriores, sin clave foránea para que una recarga no las borre: `ad_tag` y `ad_tag_validation` (por `creative_id`), `ad_prediction` (por `ad_id`) y `fact_search_interest` (por `brand_id` y semana).
