"""Load validated JSONL files into Bigtable.

    python -m storage.load jobs data/raw/jobs/2026-12-14.jsonl
"""
import argparse
import json
from pathlib import Path

from storage.bigtable_store import DOC_TYPES, BigtableStore


def load_file(kind: str, path: Path, store: BigtableStore | None = None) -> int:
    store = store or BigtableStore()
    store.create_table()
    with open(path, encoding="utf-8") as handle:
        records = [json.loads(line) for line in handle if line.strip()]
    written = store.write(DOC_TYPES[kind], records)
    print(f"{written} {kind} written to Bigtable from {path}")
    return written


def main() -> None:
    parser = argparse.ArgumentParser(description="Load raw JSONL into Bigtable.")
    parser.add_argument("kind", choices=list(DOC_TYPES))
    parser.add_argument("path", type=Path)
    args = parser.parse_args()
    load_file(args.kind, args.path)


if __name__ == "__main__":
    main()
