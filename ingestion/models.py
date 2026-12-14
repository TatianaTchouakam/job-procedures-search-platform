"""Data contracts for the two kinds of documents the platform handles.

A Pydantic model describes what a valid record looks like. Any record that
does not match (missing title, wrong date, bad URL...) is rejected at the
door instead of breaking a later step of the pipeline.
"""
from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator


class JobOffer(BaseModel):
    """One job offer coming from the Arbeitnow public job board API."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="ignore")

    source: Literal["arbeitnow"] = "arbeitnow"
    source_id: str = Field(min_length=1, description="Unique id given by the source (slug).")
    title: str = Field(min_length=2)
    company: str = Field(min_length=1)
    location: str = ""
    remote: bool = False
    description_html: str = ""
    tags: list[str] = Field(default_factory=list)
    job_types: list[str] = Field(default_factory=list)
    url: HttpUrl
    published_at: datetime

    @field_validator("published_at", mode="before")
    @classmethod
    def unix_timestamp_to_datetime(cls, value):
        # The API sends a Unix timestamp (seconds); we store a UTC datetime.
        if isinstance(value, (int, float)):
            return datetime.fromtimestamp(value, tz=timezone.utc)
        return value

    @classmethod
    def from_api(cls, item: dict) -> "JobOffer":
        """Map the field names of the API to our own field names."""
        return cls(
            source_id=item.get("slug"),
            title=item.get("title"),
            company=item.get("company_name"),
            location=item.get("location") or "",
            remote=item.get("remote", False),
            description_html=item.get("description") or "",
            tags=item.get("tags") or [],
            job_types=item.get("job_types") or [],
            url=item.get("url"),
            published_at=item.get("created_at"),
        )


class Procedure(BaseModel):
    """One public procedure sheet (fiche pratique) from Service-Public.gouv.fr."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="ignore")

    source: Literal["service-public"] = "service-public"
    source_id: str = Field(pattern=r"^[A-Z]+\d+$", description="Sheet id, e.g. F1234.")
    title: str = Field(min_length=2)
    description: str = ""
    sheet_type: str = ""
    category: str = ""
    subjects: list[str] = Field(default_factory=list)
    url: HttpUrl
    modified_at: datetime | None = None
