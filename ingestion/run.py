"""Command line entry point.

    python -m ingestion.run jobs --pages 2
    python -m ingestion.run procedures --limit 300
"""
import argparse
import json
from datetime import date
from pathlib import Path

from pydantic import ValidationError

from ingestion.models import JobOffer, Procedure
from ingestion.sources import arbeitnow, service_public

RAW_DIR = Path("data/raw")


def validate(raw_items, builder):
    """Split raw items into valid Pydantic objects and rejected items with their error."""
    valid, rejected = [], []
    for item in raw_items:
        try:
            valid.append(builder(item))
        except ValidationError as error:
            rejected.append({"item": item, "errors": error.errors(include_url=False)})
    return valid, rejected


def save_jsonl(records, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False, default=str) + "\n")


def run(kind: str, pages: int = 1, limit: int | None = None, export: Path | None = None) -> dict:
    today = date.today().isoformat()
    if kind == "jobs":
        raw = arbeitnow.fetch_jobs(max_pages=pages)
        valid, rejected = validate(raw, JobOffer.from_api)
    else:
        export = export or RAW_DIR / "service_public" / "export.zip"
        if not export.exists():
            service_public.download_export(export)
        raw = list(service_public.iter_sheets(export))
        if limit:
            raw = raw[:limit]
        valid, rejected = validate(raw, lambda item: Procedure(**item))

    out = RAW_DIR / kind / f"{today}.jsonl"
    save_jsonl([v.model_dump(mode="json") for v in valid], out)
    if rejected:
        save_jsonl(rejected, RAW_DIR / kind / f"{today}.rejected.jsonl")
    summary = {"kind": kind, "fetched": len(raw), "valid": len(valid), "rejected": len(rejected), "file": str(out)}
    print(json.dumps(summary, indent=2))
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch and validate public data.")
    parser.add_argument("kind", choices=["jobs", "procedures"])
    parser.add_argument("--pages", type=int, default=1, help="Job API pages to fetch.")
    parser.add_argument("--limit", type=int, default=None, help="Max procedure sheets to keep.")
    parser.add_argument("--export", type=Path, default=None, help="Local Service-Public export file.")
    args = parser.parse_args()
    run(args.kind, pages=args.pages, limit=args.limit, export=args.export)


if __name__ == "__main__":
    main()
