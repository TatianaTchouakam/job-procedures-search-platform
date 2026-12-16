from datetime import date

from search.indexer import strip_html, to_search_document
from search.queries import build_search_query
from storage.bigtable_store import row_key


def test_row_key_groups_documents_by_type():
    assert row_key("job", "arbeitnow", "abc") == b"job#arbeitnow#abc"
    assert row_key("procedure", "service-public", "F1").startswith(b"procedure#")


def test_strip_html_removes_tags_and_entities():
    assert strip_html("<p>SQL &amp; <b>Python</b></p>\n") == "SQL & Python"


def test_strip_html_handles_escaped_html():
    assert strip_html("&lt;h1&gt;&lt;strong&gt;Développeur&lt;/strong&gt;&lt;/h1&gt; &amp;amp; Java") == "Développeur & Java"


def test_job_document_shape():
    doc = to_search_document("job", {
        "source": "arbeitnow", "source_id": "x", "title": "Dev", "company": "ACME",
        "location": "Berlin", "description_html": "<p>Hi</p>", "job_types": ["Full Time"],
        "tags": ["IT"], "remote": True, "published_at": "2026-12-01T00:00:00Z", "url": "https://e.com/x",
    })
    assert doc["city"] == "Berlin" and doc["category"] == ["Full Time"] and doc["description"] == "Hi"


def test_procedure_document_shape():
    doc = to_search_document("procedure", {
        "source": "service-public", "source_id": "F1", "title": "Passeport", "description": "",
        "category": "Papiers", "subjects": [], "url": "https://e.fr/F1", "modified_at": "2026-01-01",
    })
    assert doc["doc_type"] == "procedure" and doc["category"] == ["Papiers"] and doc["city"] is None


def test_query_contains_fuzzy_clause_and_filters():
    query = build_search_query("devlopper", doc_type="job", city="Berlin", date_from=date(2026, 1, 1))
    should = query["bool"]["must"][0]["bool"]["should"]
    assert any(c["multi_match"].get("fuzziness") == "AUTO" for c in should)
    assert {"term": {"city": "Berlin"}} in query["bool"]["filter"]
    assert {"range": {"published_at": {"gte": "2026-01-01"}}} in query["bool"]["filter"]


def test_empty_query_matches_everything():
    assert build_search_query("")["bool"]["must"] == [{"match_all": {}}]
