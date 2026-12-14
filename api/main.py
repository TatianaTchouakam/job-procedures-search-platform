"""HTTP API on top of the search index.

    uvicorn api.main:app --reload
"""
from datetime import date
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, Query
from elasticsearch import Elasticsearch
from elasticsearch import ApiError, TransportError

from search import queries
from search.client import get_client

app = FastAPI(
    title="Job & Procedures Search API",
    version="0.1.0",
    description="Search public job offers and public administrative procedures.",
)


def es_client() -> Elasticsearch:
    return get_client()


@app.get("/health")
def health(es: Elasticsearch = Depends(es_client)) -> dict:
    return {"status": "ok", "elasticsearch": es.ping()}


@app.get("/search")
def search(
    q: str = Query("", description="Free text, typos allowed."),
    type: Literal["job", "procedure"] | None = Query(None, description="Restrict to one document type."),
    city: str | None = None,
    category: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    size: int = Query(10, ge=1, le=50),
    page: int = Query(1, ge=1),
    es: Elasticsearch = Depends(es_client),
) -> dict:
    try:
        return queries.search(
            es, q, size=size, page=page, doc_type=type, city=city, category=category,
            date_from=date_from, date_to=date_to,
        )
    except (ApiError, TransportError) as error:
        raise HTTPException(status_code=503, detail=f"Search backend unavailable: {error}") from error


@app.get("/stats")
def stats(es: Elasticsearch = Depends(es_client)) -> dict:
    try:
        return queries.stats(es)
    except (ApiError, TransportError) as error:
        raise HTTPException(status_code=503, detail=f"Search backend unavailable: {error}") from error
