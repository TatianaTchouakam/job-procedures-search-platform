# Delivery plan

The platform is delivered in five sprints, from the foundation to production readiness.
A sprint starts only when the previous one is running end to end.

---

## Sprint 1 — Foundation

**Delivery goal:** a user can search public job offers and public procedure sheets through an
API, on a stack that starts with one Docker Compose command.

**User stories**
- As a data engineer, I want every incoming record validated against a schema, so that bad
  data never reaches storage.
- As a data engineer, I want raw records stored in Bigtable with a meaningful row key, so that
  I can read the latest version of any document quickly.
- As a user, I want to search offers and procedures with typos, synonyms and filters
  (city, category, date), with the matching words highlighted.
- As an analyst, I want a Kibana dashboard showing volumes by source, category and date.
- As a developer, I want `/search` and `/stats` endpoints documented with OpenAPI.
- As a maintainer, I want tests to run automatically on every push.

**Acceptance criteria**
- `python -m ingestion.run jobs` and `... procedures` write valid records and a separate
  rejected file; invalid records are counted, not silently dropped.
- Bigtable emulator runs in Docker; row key and column families are documented in the code.
- Elasticsearch index uses French and English analyzers, a synonym list and fuzzy matching.
- `GET /search?q=...&city=...&category=...` returns highlighted hits; `GET /stats` returns counts.
- `docker compose up -d` starts the light stack (Bigtable emulator, Elasticsearch, API, about 1.5 GB RAM);
  `--profile dashboards` adds Kibana with an imported overview dashboard.
- `pytest` passes locally and in GitHub Actions.

**Demo:** ingest → Bigtable → index → search "devlopper" through the API → Kibana dashboard.

**Technical retrospective:** _to be completed at sprint review._

---

## Sprint 2 — Transformation

**Delivery goal:** raw data is turned into trusted, documented bronze/silver/gold tables and the
whole pipeline runs every day without manual action.

**User stories**
- As an analyst, I want clean silver and gold tables (deduplicated, normalised cities and dates).
- As a data engineer, I want quality checks that stop the pipeline when data is broken.
- As an operator, I want a daily Airflow DAG: ingestion → Bigtable → dbt → quality → indexing.
- As a user, I want frequent searches to answer faster thanks to a cache.

**Acceptance criteria**
- dbt project on DuckDB (and PostgreSQL profile) with bronze, silver and gold models.
- dbt tests (unique, not_null, accepted_values, relationships) and generated `dbt docs`.
- Great Expectations suite on the gold tables, run as a DAG task.
- Airflow DAG scheduled daily with retries; a failed check blocks indexing.
- Redis cache on `/search` with a TTL; cache hit ratio exposed in `/stats`.

**Demo:** trigger the DAG, show lineage in `dbt docs`, break a record and watch the check fail.

**Technical retrospective:** _to be completed at sprint review._

---

## Sprint 3 — Big data and streaming

**Delivery goal:** new records flow as events, land in an open table format and are processed
at scale, with lineage tracked end to end.

**User stories**
- As a data engineer, I want ingestion to publish events to a topic so that consumers are decoupled.
- As a data engineer, I want a data lake on object storage with versioned tables.
- As a data engineer, I want a Spark job (Scala and PySpark) computing aggregated statistics.
- As an auditor, I want to see where each dataset comes from and which job produced it.

**Acceptance criteria**
- Redpanda (Kafka API) topics `jobs.raw` and `procedures.raw`; producer and consumer with tests.
- MinIO bucket with Apache Iceberg tables written by Spark.
- Scala Spark job built with sbt; PySpark equivalent for comparison.
- OpenLineage events visible in Marquez for Airflow, dbt and Spark.

**Demo:** publish an event, see it in the Iceberg table, open its lineage graph in Marquez.

**Technical retrospective:** _to be completed at sprint review._

---

## Sprint 4 — Semantic search, RAG and machine learning

**Delivery goal:** users and agents can ask questions in natural language, and offers are
classified by occupation automatically.

**User stories**
- As a user, I want semantic search that finds relevant documents even without shared keywords.
- As a user, I want answers to questions about procedures, grounded in the official sheets.
- As an agent, I want MCP tools `search_jobs`, `search_procedures` and `index_stats`.
- As a recruiter, I want each offer tagged with an occupation category.
- As an analyst, I want dashboards in Superset on the gold tables.

**Acceptance criteria**
- Embeddings from a free local model stored in Elasticsearch (dense_vector) with hybrid search.
- RAG chain with LangChain over the procedures index, answers include source links.
- MCP server tested with MCP Inspector and with pytest.
- scikit-learn classifier tracked in MLflow (parameters, metrics, model registry).
- Superset dashboard connected to the gold tables.

**Demo:** ask "how do I renew my ID card?", get an answer with sources; call the MCP tools.

**Technical retrospective:** _to be completed at sprint review._

---

## Sprint 5 — Production readiness

**Delivery goal:** the platform is deployable, observable and secured with automated checks.

**User stories**
- As an operator, I want the API deployed on Kubernetes with a Helm chart.
- As an operator, I want infrastructure described as code and a server provisioned automatically.
- As an operator, I want metrics, dashboards and alerts.
- As a maintainer, I want the same pipeline (lint, tests, build, scan) on GitHub Actions,
  GitLab CI and Jenkins, plus code quality and vulnerability reports.

**Acceptance criteria**
- Helm chart for the API installed on kind; Terraform (Docker and Kubernetes providers) applies locally.
- Ansible playbook installs Docker and deploys the stack on a local Linux VM.
- Prometheus scrapes the API; Grafana dashboard and one alert rule.
- `.gitlab-ci.yml`, `Jenkinsfile` and GitHub Actions run lint (ruff, mypy), tests, Docker build and Trivy scan.
- SonarQube Community analysis and pre-commit hooks.

**Demo:** `helm install`, Grafana dashboard under load, an alert firing, green pipelines.

**Technical retrospective:** _to be completed at sprint review._
