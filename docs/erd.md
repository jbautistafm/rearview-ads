# Modelo de datos

> Status: skeleton, completed in week 3 together with sql/01_schema.sql. GitHub renders this diagram.

```mermaid
erDiagram
    dim_brand ||--o{ dim_page : has
    dim_page ||--o{ fact_ad : publishes
    fact_ad ||--o{ ad_audience_target : targets
    fact_ad ||--o{ ad_audience_reach : reaches
    fact_ad ||--o| ad_tag : tagged
    fact_ad ||--o| ad_tag_validation : validated
    fact_ad ||--o| ad_prediction : scored
    dim_brand ||--o{ fact_search_interest : searched
```
