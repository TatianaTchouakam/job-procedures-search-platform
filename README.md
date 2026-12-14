# Job & Procedures Search Platform

End-to-end data platform that collects public job offers and public administrative procedure
sheets, stores the raw data, and makes everything searchable through an API and dashboards.

> Delivered sprint by sprint — see [docs/sprints.md](docs/sprints.md). Current state: **Sprint 1 (Foundation)**.

## Architecture (Sprint 1)

```
 Arbeitnow API ─┐                        ┌──────────────────┐
                ├─► Ingestion (Python) ─►│ Bigtable         │─► Indexer ─► Elasticsearch ─┬─► FastAPI  /search /stats
 Service-Public ┘   Pydantic validation  │ raw_documents    │              (FR/EN, fuzzy,  └─► Kibana dashboard
 open-data export   rejected records     │ meta | payload   │               synonyms)
                                         └──────────────────┘
```

| Component | Role in the platform |
|---|---|
| Python + Pydantic | Fetch data from official sources and reject records that break the data contract |
| Bigtable (emulator) | Raw document store, one row per document, versioned payloads |
| Elasticsearch | Full-text search: French/English analyzers, typo tolerance, synonyms, filters, highlighting |
| Kibana | Overview dashboard (volumes by type, city, category, date) |
| FastAPI | HTTP API with OpenAPI docs at `/docs` |
| Docker Compose | Runs the stack; a light default and optional profiles |
| pytest + GitHub Actions | Unit tests, integration tests against real services, Docker build |

## Quick start

Requirements: Docker with Compose.

```bash
docker compose up -d                         # 1. start Bigtable emulator, Elasticsearch and the API
docker compose run --rm pipeline             # 2. fetch, validate, store and index the public data
open http://localhost:8000/docs              # 3. try the API
```

Offline run with the sample files: `make pipeline-sample`.
Dashboards: `docker compose --profile dashboards up -d && make dashboard`, then open
<http://localhost:5601/app/dashboards#/view/jpsp-overview>.

## Example queries

```bash
curl "localhost:8000/search?q=devlopper"                       # typo tolerant -> "Python Developer"
curl "localhost:8000/search?q=entwickler"                      # synonyms DE/EN/FR -> "Developer"
curl "localhost:8000/search?q=cni&type=procedure"              # synonym -> "Carte d'identité"
curl "localhost:8000/search?q=data&city=munchen"               # filter ignores case and accents
curl "localhost:8000/search?q=data&type=job&date_from=2026-01-01"
curl "localhost:8000/stats"
```

Matched words are returned in a `highlight` object wrapped in `<mark>` tags.

## Data model

**Bigtable** — table `raw_documents`

- Row key `<doc_type>#<source>#<source_id>` (e.g. `job#arbeitnow#data-analyst-berlin-1`):
  documents of one type are stored together (fast prefix scan), single documents are read by key,
  and writes are spread across the key space (no timestamp prefix, no hotspot).
- Column family `meta` (1 version): title, url, source, ingested_at.
- Column family `payload` (3 versions): the full validated record as JSON.

**Elasticsearch** — indices `jobs` and `procedures` behind the alias `documents`, sharing one mapping
(`search/index_config.py`).

## Screenshot

![Kibana overview dashboard](docs/images/kibana-dashboard.png)

## Development

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
pytest -m "not integration"     # unit tests
docker compose up -d && pytest -m integration
```

## Data sources and licences

- **Jobs:** [Arbeitnow job board API](https://www.arbeitnow.com/api/job-board-api) — free public API, no key.
- **Procedures:** [Fiches pratiques Service-Public.gouv.fr](https://www.data.gouv.fr/datasets/fiches-pratiques-et-ressources-de-service-public-gouv-fr-particuliers)
  — source: Service-Public.gouv.fr / DILA, Licence Ouverte / Etalab 2.0.
- `samples/` contains a few fictitious records for offline runs and tests.
