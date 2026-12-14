"""Search and statistics queries."""
from datetime import date

from elasticsearch import Elasticsearch

from search.index_config import ALIAS, INDICES

SEARCH_FIELDS = ["title^3", "title.fr^2", "title.en^2", "description", "description.fr", "description.en", "tags"]


def build_search_query(
    q: str,
    doc_type: str | None = None,
    city: str | None = None,
    category: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
) -> dict:
    """Full-text query, tolerant to typos, with optional exact filters."""
    filters: list[dict] = []
    if doc_type:
        filters.append({"term": {"doc_type": doc_type}})
    if city:
        filters.append({"term": {"city": city}})
    if category:
        filters.append({"term": {"category": category}})
    if date_from or date_to:
        bounds = {}
        if date_from:
            bounds["gte"] = date_from.isoformat()
        if date_to:
            bounds["lte"] = date_to.isoformat()
        filters.append({"range": {"published_at": bounds}})

    must = (
        {
            "bool": {
                "should": [
                    # exact phrase and words first, then fuzzy matches (typos)
                    {"multi_match": {"query": q, "fields": SEARCH_FIELDS, "type": "phrase", "boost": 3}},
                    {"multi_match": {"query": q, "fields": SEARCH_FIELDS, "operator": "and"}},
                    {"multi_match": {"query": q, "fields": ["title", "description", "tags"], "fuzziness": "AUTO", "prefix_length": 1}},
                ],
                "minimum_should_match": 1,
            }
        }
        if q
        else {"match_all": {}}
    )
    return {"bool": {"must": [must], "filter": filters}}


HIGHLIGHT = {
    "pre_tags": ["<mark>"],
    "post_tags": ["</mark>"],
    "require_field_match": False,
    "fields": {"title": {"number_of_fragments": 0}, "description": {"fragment_size": 160, "number_of_fragments": 2}},
}


def search(es: Elasticsearch, q: str, size: int = 10, page: int = 1, **filters) -> dict:
    response = es.search(
        index=ALIAS,
        query=build_search_query(q, **filters),
        highlight=HIGHLIGHT,
        size=size,
        from_=(page - 1) * size,
        source_excludes=["description"],
    )
    hits = [
        {**hit["_source"], "score": hit["_score"], "highlight": hit.get("highlight", {})}
        for hit in response["hits"]["hits"]
    ]
    return {"total": response["hits"]["total"]["value"], "page": page, "size": size, "results": hits}


def stats(es: Elasticsearch) -> dict:
    response = es.search(
        index=ALIAS,
        size=0,
        aggs={
            "by_type": {"terms": {"field": "doc_type"}},
            "top_cities": {"terms": {"field": "city.display", "size": 10}},
            "top_categories": {"terms": {"field": "category.display", "size": 10}},
            "latest": {"max": {"field": "published_at"}},
        },
    )
    aggs = response["aggregations"]

    def buckets(name):
        return {b["key"]: b["doc_count"] for b in aggs[name]["buckets"]}

    return {
        "total": response["hits"]["total"]["value"],
        "by_type": buckets("by_type"),
        "top_cities": buckets("top_cities"),
        "top_categories": buckets("top_categories"),
        "latest_published_at": aggs["latest"].get("value_as_string"),
        "indices": list(INDICES.values()),
    }
