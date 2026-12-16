"""Read the latest documents from Bigtable and (re)index them in Elasticsearch.

    python -m search.indexer
"""
import html
import re

from elasticsearch import Elasticsearch, helpers

from search.client import get_client
from search.index_config import ALIAS, INDICES, MAPPINGS, SETTINGS
from storage.bigtable_store import BigtableStore

TAG_RE = re.compile(r"<[^>]+>")
SPACE_RE = re.compile(r"\s+")


def strip_html(value: str) -> str:
    # Some sources send escaped HTML ("&lt;p&gt;"): unescape first, then remove the tags.
    text = TAG_RE.sub(" ", html.unescape(value or ""))
    return SPACE_RE.sub(" ", html.unescape(text)).strip()


def to_search_document(doc_type: str, record: dict) -> dict:
    """Map a raw record to the common search document shape."""
    if doc_type == "job":
        return {
            "doc_type": "job",
            "source": record["source"],
            "source_id": record["source_id"],
            "title": record["title"],
            "description": strip_html(record.get("description_html", "")),
            "company": record.get("company"),
            "city": record.get("location") or None,
            "category": record.get("job_types") or [],
            "tags": record.get("tags") or [],
            "remote": record.get("remote", False),
            "published_at": record.get("published_at"),
            "url": record["url"],
        }
    return {
        "doc_type": "procedure",
        "source": record["source"],
        "source_id": record["source_id"],
        "title": record["title"],
        "description": strip_html(record.get("description", "")),
        "company": None,
        "city": None,
        "category": [record["category"]] if record.get("category") else [],
        "tags": record.get("subjects") or [],
        "remote": False,
        "published_at": record.get("modified_at"),
        "url": record["url"],
    }


def ensure_indices(es: Elasticsearch) -> None:
    for index in INDICES.values():
        if not es.indices.exists(index=index):
            es.indices.create(index=index, settings=SETTINGS, mappings=MAPPINGS, aliases={ALIAS: {}})


def index_all(es: Elasticsearch | None = None, store: BigtableStore | None = None) -> dict:
    es = es or get_client()
    store = store or BigtableStore()
    ensure_indices(es)
    counts = {}
    for doc_type, index in INDICES.items():
        actions = (
            {"_index": index, "_id": f"{doc['source']}#{doc['source_id']}", "_source": doc}
            for doc in (to_search_document(doc_type, r) for r in store.scan(doc_type))
        )
        ok, errors = helpers.bulk(es, actions, raise_on_error=False)
        counts[index] = {"indexed": ok, "errors": len(errors)}
    es.indices.refresh(index=ALIAS)
    print(counts)
    return counts


if __name__ == "__main__":
    index_all()
