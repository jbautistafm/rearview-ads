# Decisiones del proyecto

Registro de decisiones técnicas y de alcance, con fecha y motivo. Se rellena durante todo el proyecto.

| Fecha | Decisión | Motivo |
|---|---|---|
| 12/12/2026 | Base de datos DuckDB | Un solo fichero, fácil de desplegar con la web. El profesor lo aceptó (16/12/2026) |
| 13/12/2026 | Filtrar por `page_id` oficiales | La búsqueda por palabra devuelve concesionarios y medios |
| 13/12/2026 | Tesla y Lynk & Co con página global | No tienen página española |
| 16/12/2026 | Web Streamlit en la demo y API de un LLM | Aprobado por el profesor. Entrega el 20/03/2027 |
| 17/12/2026 | Descarga completa de las 22 marcas con `--all`, repetida cada mes | La API solo guarda ~1 año (DSA); repetirla alarga la serie hacia delante |
| 17/12/2026 | Guardar el JSON en bruto tal cual | No se pierde ningún campo; se aplana al cargar en DuckDB |
| 17/12/2026 | Analizar mensajes por creatividad única (texto + título), no por `ad_id` | Un mismo texto aparece de media en 3,5 anuncios por segmentaciones y tests |
