# Calidad de datos y decisiones de limpieza

> Recuentos de la primera extracción completa (17/12/2026): 24.924 anuncios, 22 marcas. Las decisiones se aplican en la semana 4.

| Problema | Cuántos casos | Decisión | Dónde se aplica |
|---|---|---|---|
| Duplicados (mismo texto, varios `ad_id`) | 24.924 anuncios, 5.901 creatividades únicas tras normalizar (4,2 anuncios de media, máximo 302) | `dim_creative.creative_id` | `02_staging.sql` |
| Mismo anuncio en varios ficheros (descargas de prueba y mensuales) | 27.064 filas en bruto, 24.924 anuncios | Se queda la fila del fichero más reciente | `02_staging.sql` (`QUALIFY row_number()`) |
| Ficheros de prueba de una página (100 anuncios) | 23 ficheros, todos repetidos en la descarga completa | Borrarlos; `load.find_redundant_files` los detecta | `src/transform/load.py` |
| Anuncios activos sin `stop_date` | 1.526 | Duración hasta la extracción, censurado | `clean.compute_duration` |
| Inicio antes de la ventana de un año | 1.465 (el más antiguo, 2021) | Truncado por la izquierda, fuera del modelo | `clean.flag_left_truncated` |
| Texto vacío | 1.806 (Lexus 624, Volkswagen 270) | `body_is_empty`, sin etiquetar | `clean.is_empty_body` |
| Varias versiones de texto | 1.931 | Primera como principal | `clean.pick_main_body` |
| Segmentación "todas las edades" | 13.334 (18-65) | `broad_targeting` | `clean.flag_broad_targeting` |
| `eu_total_reach` nulo | 63 | Nulo, sin imputar | |
| Inicio y fin el mismo día | 1.289 | Se mantienen; duración 1 día | `clean.compute_duration` |
| Segmentación local (provincia o ciudad) | 3.665 (Xpeng 1.625) | Variable `is_local_targeting` (semana 4), a partir de `ad_target_location` | `02_staging.sql` |
| Alcance fuera de España | El desglose incluye FR, PT, DE... | Se guarda el país; los análisis filtran `country = 'ES'` | `ad_audience_reach` |
| Fechas | Todas llegan como `AAAA-MM-DD`, sin hora | Se convierten a `DATE` sin ajuste de zona horaria | `02_staging.sql` |
| Trends no comparable entre consultas | | Reescalado con marca ancla | `google_trends.rescale_to_anchor` |
