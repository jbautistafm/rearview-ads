# Rearview Ads

**Inteligencia publicitaria de la competencia para el mercado del automóvil en España, a partir de la Biblioteca de anuncios de Meta.**

> Proyecto final del bootcamp de Data Analytics de Ironhack. En construcción.

## ¿Qué es?

Rearview Ads descarga los anuncios que publican en Facebook e Instagram 22 marcas de coches en España, los guarda en una base de datos y los analiza para responder preguntas de negocio:

- ¿Qué marcas anuncian más y con qué mensajes?
- ¿Las marcas chinas compiten con un ángulo de precio?
- ¿Los anuncios que funcionan duran más tiempo activos?
- ¿Más actividad publicitaria se traduce en más búsquedas en Google?
- ¿A qué público llega cada marca (edad y sexo)?

Sobre esos datos se construyen un dashboard en Tableau, un modelo que predice qué anuncios serán "ganadores", una web con login y **Nerón**, un agente de IA que responde preguntas sobre la base de datos.

## Fuentes de datos

| Fuente | Qué aporta |
|---|---|
| [Meta Ad Library API](https://www.facebook.com/ads/library/api/) | Texto, fechas, plataformas, alcance y segmentación de cada anuncio (UE) |
| Google Trends | Interés de búsqueda por marca en España |

Solo se usan datos públicos.

## Estructura

```
config.yaml        Configuración (marcas, campos de la API, rutas)
src/               Código Python
  config.py        Carga de configuración y secretos
  db.py            Conexión a DuckDB
  extract/         Extractores de datos (Meta Ad Library)
sql/               Esquema y consultas de análisis
tests/             Tests (pytest)
data/              Datos en bruto y procesados (no se suben a Git)
notebooks/         Exploración y tests estadísticos
app/               Web (Streamlit)
dashboards/        Tableau
docs/              Documentación
```

## Puesta en marcha

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  (Linux/Mac: source .venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env          # y rellena META_ACCESS_TOKEN
pytest
```

Descargar anuncios:

```bash
python -m src.extract.meta_ads --brand BYD --max-pages 1
python -m src.extract.meta_ads --search "coche eléctrico" --max-pages 1
```

Los ficheros se guardan en `data/raw/` sin el token de acceso.

## Estado

- [x] Estructura, configuración y tests
- [x] Extractor de la Meta Ad Library
- [ ] Base de datos y carga
- [ ] Análisis SQL e hipótesis
- [ ] Dashboard en Tableau
- [ ] Modelo de anuncios ganadores
- [ ] Web y agente Nerón

## Licencia

MIT
