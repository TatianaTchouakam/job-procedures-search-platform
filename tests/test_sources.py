import zipfile
from pathlib import Path

from ingestion.models import Procedure
from ingestion.run import validate
from ingestion.sources import arbeitnow, service_public

FIXTURE = Path(__file__).parent / "fixtures" / "F1234.xml"


def test_parse_sheet_reads_dublin_core_fields():
    sheet = service_public.parse_sheet(FIXTURE.read_bytes())
    assert sheet["source_id"] == "F1234"
    assert sheet["title"].startswith("Carte d'identité")
    assert sheet["category"] == "Papiers - Citoyenneté - Élections"
    assert sheet["modified_at"] == "2026-11-02"
    assert Procedure(**sheet).url.host == "www.service-public.gouv.fr"


def test_iter_sheets_reads_a_zip(tmp_path):
    export = tmp_path / "export.zip"
    with zipfile.ZipFile(export, "w") as archive:
        archive.write(FIXTURE, "vosdroits/F1234.xml")
        archive.writestr("vosdroits/N19810.xml", "<Publication ID='N19810'/>")  # not a sheet
    sheets = list(service_public.iter_sheets(export))
    assert [s["source_id"] for s in sheets] == ["F1234"]


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        pass

    def json(self):
        return self.payload


class FakeSession:
    """Stands in for the HTTP client so the test never calls the real API."""

    def __init__(self, pages):
        self.pages = pages
        self.calls = 0

    def get(self, url, params, timeout):
        self.calls += 1
        return FakeResponse(self.pages[params["page"] - 1])


def test_fetch_jobs_stops_when_no_next_page(monkeypatch):
    monkeypatch.setattr(arbeitnow.time, "sleep", lambda _: None)
    session = FakeSession([{"data": [{"slug": "a"}], "links": {"next": None}}])
    assert arbeitnow.fetch_jobs(max_pages=5, session=session) == [{"slug": "a"}]
    assert session.calls == 1


def test_validate_splits_valid_and_rejected():
    good = service_public.parse_sheet(FIXTURE.read_bytes())
    bad = {**good, "source_id": "???"}
    valid, rejected = validate([good, bad], lambda item: Procedure(**item))
    assert len(valid) == 1 and len(rejected) == 1
    assert rejected[0]["errors"][0]["loc"] == ("source_id",)
