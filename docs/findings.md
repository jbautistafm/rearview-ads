# Hallazgos candidatos

## 1. Xpeng y Lynk & Co segmentan casi todo por ciudad; BYD y Toyota, casi nada (21/12/2026)
- Dato: Xpeng segmenta por ciudad, provincia o código postal el 96,8 % de sus anuncios y Lynk & Co el 99,2 %. MG, el 26,4 %. BYD y Omoda & Jaecoo no llegan al 1 % y Toyota está en el 0 %.
- Lectura posible: abren red de concesionarios ciudad a ciudad.
- Por comprobar: Lynk & Co usa página global, ¿sus ciudades son de España?
- Consulta:

```sql
WITH local_ads AS (
    SELECT DISTINCT ad_id FROM ad_target_location
    WHERE NOT is_excluded AND location_type NOT IN ('countries', 'country_groups')
)
SELECT b.brand_name, count(*) AS ads, count(l.ad_id) AS local_ads,
       round(100.0 * count(l.ad_id) / count(*), 1) AS pct_local
FROM fact_ad f
JOIN dim_brand b USING (brand_id)
LEFT JOIN local_ads l USING (ad_id)
GROUP BY b.brand_name
ORDER BY pct_local DESC;
```
