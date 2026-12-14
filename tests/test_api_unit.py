import pytest
from fastapi.testclient import TestClient

from api.main import app, es_client


class FakeES:
    def __init__(self):
        self.last_query = None

    def ping(self):
        return True

    def search(self, **kwargs):
        self.last_query = kwargs
        if kwargs.get("aggs"):
            empty = {"buckets": []}
            return {"hits": {"total": {"value": 0}}, "aggregations": {
                "by_type": empty, "top_cities": empty, "top_categories": empty, "latest": {}}}
        return {"hits": {"total": {"value": 1}, "hits": [
            {"_score": 1.0, "_source": {"title": "Python Developer", "doc_type": "job"},
             "highlight": {"title": ["Python <mark>Developer</mark>"]}}]}}


fake = FakeES()
client = TestClient(app)


@pytest.fixture(autouse=True)
def fake_elasticsearch():
    app.dependency_overrides[es_client] = lambda: fake
    yield
    app.dependency_overrides.clear()


def test_search_returns_results_and_highlight():
    response = client.get("/search", params={"q": "developer", "type": "job", "city": "Berlin"})
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["results"][0]["highlight"]["title"] == ["Python <mark>Developer</mark>"]
    assert {"term": {"city": "Berlin"}} in fake.last_query["query"]["bool"]["filter"]


def test_search_rejects_unknown_type():
    assert client.get("/search", params={"type": "car"}).status_code == 422


def test_stats_shape():
    body = client.get("/stats").json()
    assert set(body) >= {"total", "by_type", "top_cities", "top_categories"}
