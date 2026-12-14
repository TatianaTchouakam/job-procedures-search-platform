#!/usr/bin/env bash
# Import the data view and the overview dashboard into Kibana.
set -euo pipefail
KIBANA_URL="${KIBANA_URL:-http://localhost:5601}"

echo "Waiting for Kibana at ${KIBANA_URL}..."
until curl -fs "${KIBANA_URL}/api/status" | grep -q '"level":"available"'; do sleep 5; done

curl -fsS -X POST "${KIBANA_URL}/api/saved_objects/_import?overwrite=true" \
  -H "kbn-xsrf: true" \
  --form file=@"$(dirname "$0")/../kibana/dashboard.ndjson" > /dev/null
echo "Dashboard ready: ${KIBANA_URL}/app/dashboards#/view/jpsp-overview"
