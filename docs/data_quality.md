# Calidad de datos y decisiones de limpieza

> Status: skeleton, filled in week 4.

| Problema | Cuántos casos | Decisión | Dónde se aplica |
|---|---|---|---|
| Duplicados (mismo texto, varios `ad_id`) | | `creative_group_id` | `clean.normalise_text` |
| Anuncios activos sin `stop_date` | | Duración hasta la extracción, censurado | `clean.compute_duration` |
| Inicio antes de la ventana de un año | | Truncado por la izquierda, fuera del modelo | `clean.flag_left_truncated` |
| Texto vacío | | `body_is_empty`, sin etiquetar | `clean.is_empty_body` |
| Varias versiones de texto | | Primera como principal | `clean.pick_main_body` |
| Segmentación "todas las edades" | | `broad_targeting` | `clean.flag_broad_targeting` |
| `eu_total_reach` nulo | | Nulo, sin imputar | |
| Fechas en UTC | | Fecha local de Madrid | `02_staging.sql` |
| Trends no comparable entre consultas | | Reescalado con marca ancla | `google_trends.rescale_to_anchor` |
