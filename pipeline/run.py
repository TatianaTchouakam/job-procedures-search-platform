"""Run the pipeline end to end: ingestion -> Bigtable -> Elasticsearch.

    python -m pipeline.run                       # fetch from the public sources
    python -m pipeline.run --jobs-file a.jsonl --procedures-file b.jsonl   # load local files
"""
import argparse
from pathlib import Path

from ingestion.run import run as ingest
from search.indexer import index_all
from storage.bigtable_store import BigtableStore
from storage.load import load_file


def main() -> None:
    parser = argparse.ArgumentParser(description="Run ingestion, storage and indexing.")
    parser.add_argument("--pages", type=int, default=2, help="Job API pages to fetch.")
    parser.add_argument("--limit", type=int, default=500, help="Max procedure sheets to keep.")
    parser.add_argument("--jobs-file", type=Path, help="Use this validated JSONL file instead of the API.")
    parser.add_argument("--procedures-file", type=Path, help="Use this validated JSONL file instead of the export.")
    args = parser.parse_args()

    store = BigtableStore()
    jobs = args.jobs_file or Path(ingest("jobs", pages=args.pages)["file"])
    procedures = args.procedures_file or Path(ingest("procedures", limit=args.limit)["file"])
    load_file("jobs", jobs, store)
    load_file("procedures", procedures, store)
    index_all(store=store)


if __name__ == "__main__":
    main()
