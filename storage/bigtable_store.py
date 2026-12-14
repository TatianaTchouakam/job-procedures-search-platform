"""Raw document store on Cloud Bigtable (local emulator in development).

Table design
------------
Table ``raw_documents``, one row per document:

* Row key: ``<doc_type>#<source>#<source_id>``, for example
  ``job#arbeitnow#data-analyst-berlin-123`` or ``procedure#service-public#F1234``.
  Bigtable sorts rows by key, so all jobs sit next to each other and all
  procedures sit next to each other: reading one type is a fast prefix scan,
  and reading one document is a direct key lookup. The key does not start
  with a date, so writes are spread over the key space instead of always
  hitting the same node ("hotspotting").

* Column family ``meta`` (latest version only): small fields used to filter
  and display (title, url, source, ingested_at).
* Column family ``payload`` (last 3 versions kept): the full validated record
  as JSON. Re-ingesting a document adds a new timestamped version; older
  versions beyond 3 are garbage-collected by Bigtable.
"""
import json
import os
from collections.abc import Iterable, Iterator
from datetime import datetime, timezone

from google.cloud import bigtable
from google.cloud.bigtable import column_family, row_filters
from google.cloud.bigtable.row_set import RowSet

TABLE_ID = "raw_documents"
META = "meta"
PAYLOAD = "payload"
DOC_TYPES = {"jobs": "job", "procedures": "procedure"}


def row_key(doc_type: str, source: str, source_id: str) -> bytes:
    return f"{doc_type}#{source}#{source_id}".encode()


class BigtableStore:
    def __init__(self, project: str | None = None, instance: str | None = None):
        project = project or os.getenv("BIGTABLE_PROJECT", "local-project")
        instance = instance or os.getenv("BIGTABLE_INSTANCE", "local-instance")
        self.client = bigtable.Client(project=project, admin=True)
        self.table = self.client.instance(instance).table(TABLE_ID)

    def create_table(self) -> None:
        """Create the table and its column families if they do not exist yet."""
        if self.table.exists():
            return
        self.table.create(
            column_families={
                META: column_family.MaxVersionsGCRule(1),
                PAYLOAD: column_family.MaxVersionsGCRule(3),
            }
        )

    def write(self, doc_type: str, records: Iterable[dict]) -> int:
        now = datetime.now(timezone.utc)
        rows = []
        for record in records:
            row = self.table.direct_row(row_key(doc_type, record["source"], record["source_id"]))
            row.set_cell(META, b"title", record.get("title", "").encode(), timestamp=now)
            row.set_cell(META, b"url", str(record.get("url", "")).encode(), timestamp=now)
            row.set_cell(META, b"source", record["source"].encode(), timestamp=now)
            row.set_cell(META, b"ingested_at", now.isoformat().encode(), timestamp=now)
            row.set_cell(PAYLOAD, b"json", json.dumps(record, ensure_ascii=False).encode(), timestamp=now)
            rows.append(row)
        for start in range(0, len(rows), 500):
            for status in self.table.mutate_rows(rows[start : start + 500]):
                if status.code != 0:
                    raise RuntimeError(f"Bigtable write failed: {status.message}")
        return len(rows)

    def get(self, doc_type: str, source: str, source_id: str) -> dict | None:
        row = self.table.read_row(row_key(doc_type, source, source_id), filter_=row_filters.CellsColumnLimitFilter(1))
        return json.loads(row.cells[PAYLOAD][b"json"][0].value) if row else None

    def versions(self, doc_type: str, source: str, source_id: str) -> int:
        row = self.table.read_row(row_key(doc_type, source, source_id))
        return len(row.cells[PAYLOAD][b"json"]) if row else 0

    def scan(self, doc_type: str) -> Iterator[dict]:
        """Read the latest version of every document of one type (prefix scan)."""
        prefix = f"{doc_type}#".encode()
        row_set = RowSet()
        row_set.add_row_range_with_prefix(prefix.decode())
        rows = self.table.read_rows(
            row_set=row_set,
            filter_=row_filters.RowFilterChain(
                filters=[row_filters.FamilyNameRegexFilter(PAYLOAD), row_filters.CellsColumnLimitFilter(1)]
            ),
        )
        for row in rows:
            yield json.loads(row.cells[PAYLOAD][b"json"][0].value)

    def count(self, doc_type: str) -> int:
        return sum(1 for _ in self.scan(doc_type))
