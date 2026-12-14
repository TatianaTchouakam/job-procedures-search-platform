"""Elasticsearch index settings and mappings.

Both indices share the same shape so they can be searched together through
the ``documents`` alias.

* ``title`` and ``description`` are indexed three times (multi-fields):
  - the main field uses a light multilingual analyzer (lowercase + accents removed),
  - ``.fr`` uses French stemming and stop words ("démarches" ~ "démarche"),
  - ``.en`` uses English stemming and stop words ("developers" ~ "developer").
* Synonyms are applied at search time (``synonym_graph``), so the list can be
  changed without re-indexing.
* ``city`` and ``category`` are keywords with a normalizer, so filters ignore
  case and accents ("München" matches "munchen"); the ``.display`` sub-field
  keeps the original spelling for aggregations and dashboards.
"""

ALIAS = "documents"
INDICES = {"job": "jobs", "procedure": "procedures"}

SYNONYMS = [
    "developer, développeur, entwickler, programmer",
    "data analyst, analyste de données, datenanalyst",
    "data engineer, ingénieur données",
    "internship, stage, praktikum, intern",
    "carte d'identité, carte nationale d'identité, cni",
    "permis, permis de conduire",
    "chômage, france travail, pôle emploi",
    "remote, télétravail, homeoffice",
]

SETTINGS = {
    "number_of_shards": 1,
    "number_of_replicas": 0,
    "analysis": {
        "normalizer": {
            "folded": {"type": "custom", "filter": ["lowercase", "asciifolding"]},
        },
        "filter": {
            "fr_elision": {
                "type": "elision",
                "articles_case": True,
                "articles": ["l", "m", "t", "qu", "n", "s", "j", "d", "c"],
            },
            "fr_stop": {"type": "stop", "stopwords": "_french_"},
            "fr_stemmer": {"type": "stemmer", "language": "light_french"},
            "en_stop": {"type": "stop", "stopwords": "_english_"},
            "en_stemmer": {"type": "stemmer", "language": "english"},
            "en_possessive": {"type": "stemmer", "language": "possessive_english"},
            "search_synonyms": {"type": "synonym_graph", "synonyms": SYNONYMS, "lenient": True},
        },
        "analyzer": {
            "folded": {"tokenizer": "standard", "filter": ["lowercase", "asciifolding"]},
            "folded_search": {"tokenizer": "standard", "filter": ["lowercase", "search_synonyms", "asciifolding"]},
            "french": {"tokenizer": "standard", "filter": ["fr_elision", "lowercase", "fr_stop", "asciifolding", "fr_stemmer"]},
            "english": {"tokenizer": "standard", "filter": ["en_possessive", "lowercase", "en_stop", "en_stemmer"]},
        },
    },
}

TEXT_FIELD = {
    "type": "text",
    "analyzer": "folded",
    "search_analyzer": "folded_search",
    "fields": {
        "fr": {"type": "text", "analyzer": "french"},
        "en": {"type": "text", "analyzer": "english"},
    },
}

MAPPINGS = {
    "dynamic": "strict",
    "properties": {
        "doc_type": {"type": "keyword"},
        "source": {"type": "keyword"},
        "source_id": {"type": "keyword"},
        "title": {**TEXT_FIELD, "fields": {**TEXT_FIELD["fields"], "raw": {"type": "keyword", "ignore_above": 256}}},
        "description": TEXT_FIELD,
        "company": {"type": "keyword", "normalizer": "folded"},
        "city": {"type": "keyword", "normalizer": "folded", "fields": {"display": {"type": "keyword"}}},
        "category": {"type": "keyword", "normalizer": "folded", "fields": {"display": {"type": "keyword"}}},
        "tags": {"type": "keyword", "normalizer": "folded"},
        "remote": {"type": "boolean"},
        "published_at": {"type": "date"},
        "url": {"type": "keyword", "index": False},
    },
}
