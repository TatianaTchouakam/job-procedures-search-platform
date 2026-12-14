.PHONY: up up-full pipeline pipeline-sample dashboard test test-integration down

up:               ## Light stack: Bigtable emulator, Elasticsearch, API
	docker compose up -d --build

up-full:          ## Light stack + Kibana
	docker compose --profile dashboards up -d --build

pipeline:         ## Fetch public data, store it in Bigtable, index it
	docker compose run --rm pipeline

pipeline-sample:  ## Same pipeline on the offline sample files
	docker compose run --rm pipeline python -m pipeline.run --jobs-file samples/jobs.jsonl --procedures-file samples/procedures.jsonl

dashboard:        ## Import the Kibana dashboard
	./scripts/import_kibana_dashboard.sh

test:             ## Unit tests
	pytest -m "not integration"

test-integration: ## Tests against the running stack
	pytest -m integration

down:
	docker compose --profile dashboards --profile pipeline down
