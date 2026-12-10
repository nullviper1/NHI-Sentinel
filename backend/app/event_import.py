from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field, field_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from typing import Literal
from .db import Audit, Event, Identity, ImportRecord, database
from .schema import Input, Text
from .security import admin
from .governance import assess

router = APIRouter(prefix="/api")


class Observation(Input):
    source: Text
    source_id: Text
    identity: Text
    kind: Literal["auth_success", "auth_failure"]
    at: datetime

    @field_validator("at")
    @classmethod
    def timestamp(cls, v):
        if not v.tzinfo or v > datetime.now(timezone.utc):
            raise ValueError("Expected an observed timezone-aware timestamp")
        return v.astimezone(timezone.utc)


class Batch(Input):
    events: list[Observation] = Field(max_length=2000)


@router.post("/event-imports")
def import_events(body: Batch, user=Depends(admin), db=Depends(database)):
    result = {"accepted": 0, "duplicates": 0}
    affected = {}
    for event in body.events:
        identity = db.scalar(
            select(Identity).filter_by(id=event.identity).with_for_update()
        )
        if not identity or event.source == "runtime":
            raise HTTPException(422, "Unknown identity or reserved source")
        try:
            with db.begin_nested():
                db.add(Event(**{**event.model_dump(), "at": event.at.isoformat()}))
                db.flush()
        except IntegrityError:
            result["duplicates"] += 1
            continue
        result["accepted"] += 1
        affected[identity.id] = identity
        if event.kind == "auth_success" and (
            not identity.last_seen or identity.last_seen < event.at.isoformat()
        ):
            identity.last_seen = event.at.isoformat()
            identity.activity_reliable = True
    for identity in affected.values():
        assess(db, identity)
    db.add(ImportRecord(actor=user.id, summary=result))
    db.add(
        Audit(actor=user.id, action="events.import", subject=str(result["accepted"]))
    )
    db.commit()
    return result
