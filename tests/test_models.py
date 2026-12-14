from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from ingestion.models import JobOffer, Procedure

API_ITEM = {
    "slug": "data-analyst-bielefeld-123",
    "company_name": "  Example GmbH ",
    "title": "Data Analyst (m/w/d)",
    "description": "<p>SQL and Python</p>",
    "remote": False,
    "url": "https://www.arbeitnow.com/jobs/companies/example/data-analyst-bielefeld-123",
    "tags": ["Data"],
    "job_types": ["Full Time"],
    "location": "Bielefeld",
    "created_at": 1765700000,
}


def test_job_offer_maps_api_fields():
    job = JobOffer.from_api(API_ITEM)
    assert job.source_id == "data-analyst-bielefeld-123"
    assert job.company == "Example GmbH"  # whitespace stripped
    assert job.published_at == datetime.fromtimestamp(1765700000, tz=timezone.utc)


def test_job_offer_rejects_bad_url():
    with pytest.raises(ValidationError):
        JobOffer.from_api({**API_ITEM, "url": "not a url"})


def test_job_offer_rejects_missing_title():
    with pytest.raises(ValidationError):
        JobOffer.from_api({**API_ITEM, "title": None})


def test_procedure_id_must_look_like_a_sheet_id():
    with pytest.raises(ValidationError):
        Procedure(source_id="hello", title="Test", url="https://www.service-public.gouv.fr/x")
