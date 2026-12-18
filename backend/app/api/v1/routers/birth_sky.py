"""Birth Sky: the sky on a visitor's birth date, read through six traditions.

Thin on purpose: validate, decide which panels this reader may see, delegate. A birth
date is personal data that this endpoint has no use for once it has answered, so the
route takes no database session, writes no audit record and never logs the body.
That is also why it is a POST: a date in a query string would land in every proxy and
access log between the browser and here.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import OptionalUser, rate_limiter
from app.schemas.birth_sky import BirthSkyRequest, BirthSkyResponse
from app.services import birth_sky as service
from app.services.entitlements import BIRTH_SKY_FREE_PANELS, birth_sky_panels_unlocked

router = APIRouter(tags=["birth-sky"])


@router.post(
    "/birth-sky",
    response_model=BirthSkyResponse,
    summary="The sky on a date, in six traditions",
    dependencies=[Depends(rate_limiter("birth_sky"))],
)
def birth_sky(body: BirthSkyRequest, user: OptionalUser) -> BirthSkyResponse:
    try:
        result = service.birth_sky(
            body.date,
            body.local_time,
            body.utc_offset_minutes,
            unlocked=birth_sky_panels_unlocked(user),
            free_panels=BIRTH_SKY_FREE_PANELS,
        )
    except service.BirthSkyError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return BirthSkyResponse.from_result(result)
