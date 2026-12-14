# Job & Procedures Search Platform

End-to-end data platform that collects public job offers and public administrative procedure
sheets, stores and transforms them, and makes them searchable through an API, dashboards and MCP tools.

> Work in progress — built sprint by sprint (see [docs/sprints.md](docs/sprints.md)).

## Data sources
- **Jobs:** [Arbeitnow public job board API](https://www.arbeitnow.com/api/job-board-api) (free, no key).
- **Procedures:** [Service-Public.gouv.fr procedure sheets](https://www.data.gouv.fr/datasets/fiches-pratiques-et-ressources-de-service-public-gouv-fr-particuliers)
  — source: Service-Public.gouv.fr / DILA, Licence Ouverte / Etalab 2.0.

## Quick start (current state)
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m ingestion.run jobs --pages 1
pytest -q
```
