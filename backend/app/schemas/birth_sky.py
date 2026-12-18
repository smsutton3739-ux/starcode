"""Request and response shapes for Birth Sky."""

from __future__ import annotations

import datetime as dt
from typing import Any

from pydantic import BaseModel, Field


class BirthSkyRequest(BaseModel):
    date: dt.date = Field(description="Birth date, Gregorian calendar, 1000 to 3000 CE.")
    local_time: str | None = Field(
        default=None,
        pattern=r"^([01]\d|2[0-3]):[0-5]\d$",
        description="Local clock time as HH:MM, or null when unknown.",
    )
    utc_offset_minutes: int = Field(
        default=0,
        ge=-14 * 60,
        le=14 * 60,
        description=(
            "Minutes east of UTC on that date in that place. The browser works this out "
            "from its time zone database, so the server needs none."
        ),
    )


class BirthSkyItem(BaseModel):
    claim_type: str
    text: str
    engine: str | None = None
    links: list[dict[str, str]] = Field(default_factory=list)
    citations: list[str] = Field(default_factory=list)
    citation_text: str | None = None
    native_name: str | None = None
    sky_object: dict[str, str] | None = None
    reviewed: bool | None = None
    is_range: bool = False
    blocker: str | None = None
    arcus_visionis_sources: list[str] = Field(default_factory=list)


class BirthSkyPanel(BaseModel):
    key: str
    label: str
    home: str
    status: str
    locked: bool
    items: list[BirthSkyItem]


class BirthSkyResponse(BaseModel):
    date: str
    local_time: str | None
    utc_offset_minutes: int
    time_given: bool
    heading: str
    engine: str
    time_note: str | None
    panels: list[BirthSkyPanel]
    footer: str
    reviewed_note: str | None

    @classmethod
    def from_result(cls, result: dict[str, Any]) -> BirthSkyResponse:
        return cls.model_validate(result)
