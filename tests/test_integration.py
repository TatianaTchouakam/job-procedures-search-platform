"""End-to-end checks against the running stack (docker compose up)."""
import json
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

pytestmark = pytest.mark.integration
os.environ.setdefault("BIGTABLE_EMULATOR_HOST", "localhost:8086")

SAMPLES = Path(__file__).parent.parent / "samples"


@pytest.fixture(scope="module")
def stack():
    from search.client import get_client
    from search.indexer import index_all
    from storage.bigtable_store import BigtableStore
    from storage.load import load_file

    es = get_client()
    if not es.ping():
        pytest.skip("Elasticsearch is not running")
    store = BigtableStore()
    load_file("jobs", SAMPLES / "jobs.jsonl", store)
    load_file("procedures", SAMPLES / "procedures.jsonl", store)
    index_all(es=es, store=store)
    return store


def test_bigtable_keeps_latest_version_and_history(stack):
    record = json.loads((SAMPLES / "procedures.jsonl").read_text(encoding="utf-8").splitlines()[0])
    stack.write("procedure", [{**record, "title": record["title"] + " (updated)"}])
    latest = stack.get("procedure", record["source"], record["source_id"])
    assert latest["title"].endswith("(updated)")
    assert stack.versions("procedure", record["source"], record["source_id"]) >= 2
    stack.write("procedure", [record])


def test_bigtable_prefix_scan_by_type(stack):
    assert stack.count("job") >= 6
    assert all(doc["source"] == "service-public" for doc in stack.scan("procedure"))


@pytest.fixture(scope="module")
def api(stack):
    from api.main import app

    app.dependency_overrides.clear()  # use the real Elasticsearch client
    return TestClient(app)


@pytest.mark.parametrize("query, expected", [
    ("devlopper", "Python Developer"),            # typo
    ("entwickler", "Python Developer"),           # synonym (German)
    ("cni", "Carte d'identité : demande et renouvellement"),  # synonym (French)
    ("permis conduir", "Permis de conduire : renouvellement"),  # typo + French
])
def test_search_is_tolerant(api, query, expected):
    titles = [r["title"] for r in api.get("/search", params={"q": query}).json()["results"]]
    assert expected in titles


def test_city_filter_ignores_case_and_accents(api):
    results = api.get("/search", params={"q": "data", "city": "munchen"}).json()["results"]
    assert results and all(r["city"] == "München" for r in results)


def test_highlight_marks_matched_words(api):
    result = api.get("/search", params={"q": "passeport"}).json()["results"][0]
    assert "<mark>" in result["highlight"]["title"][0]


def test_stats_counts_both_types(api):
    stats = api.get("/stats").json()
    assert stats["by_type"]["job"] >= 6 and stats["by_type"]["procedure"] >= 5
