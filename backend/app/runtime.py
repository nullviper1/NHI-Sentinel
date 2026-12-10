import base64
import binascii
import secrets
from uuid import uuid4

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import Field
from sqlalchemy import delete, select

from .db import Agent, Audit, Event, Identity, Ticket, database, now
from .governance import assess, save_identity
from .schema import Input, Inventory, Text
from .security import admin, digest, expires

router = APIRouter(prefix="/api/runtime", tags=["Local runtime"])


class Enrollment(Input):
    source_id: Text
    sponsor: Text
    public_key: str = Field(max_length=64)


class Proof(Input):
    identity: Text
    challenge: Text
    signature: str = Field(max_length=128)


def log(db, identity, kind):
    db.add(
        Event(
            identity=identity,
            kind=kind,
            source="runtime",
            source_id=str(uuid4()),
            at=now(),
        )
    )


@router.post("/agents", status_code=201)
def enroll(body: Enrollment, user=Depends(admin), db=Depends(database)):
    try:
        Ed25519PublicKey.from_public_bytes(
            base64.b64decode(body.public_key, validate=True)
        )
    except (ValueError, binascii.Error):
        raise HTTPException(422, "Expected a base64 Ed25519 public key")
    identity = save_identity(
        db,
        Inventory(
            source="runtime",
            source_id=body.source_id,
            name=body.source_id,
            kind="AI agent",
            owner=body.sponsor,
            purpose="Local resource access",
            credential_type="Ed25519",
        ),
    )
    db.add(Agent(id=identity.id, public_key=body.public_key))
    db.add(Audit(actor=user.id, action="agent.registered", subject=identity.id))
    log(db, identity.id, "registered")
    assess(db, identity)
    db.commit()
    return {"identity": identity.id}


def active_agent(db, identity):
    obj = db.scalar(select(Identity).filter_by(id=identity).with_for_update())
    if not obj or obj.status != "Active" or not db.get(Agent, identity):
        if obj:
            log(db, identity, "access_denied")
            db.commit()
        raise HTTPException(403, "Agent unavailable")
    return obj


@router.post("/challenge/{identity}")
def challenge(identity: str, db=Depends(database)):
    active_agent(db, identity)
    nonce = secrets.token_urlsafe(32)
    db.add(
        Ticket(
            id=digest(nonce), identity=identity, kind="challenge", expires=expires(30)
        )
    )
    db.commit()
    return {"challenge": nonce, "expires_in": 30}


@router.post("/token")
def token(body: Proof, db=Depends(database)):
    obj = active_agent(db, body.identity)
    consumed = db.execute(
        delete(Ticket).where(
            Ticket.id == digest(body.challenge),
            Ticket.identity == obj.id,
            Ticket.kind == "challenge",
            Ticket.expires > now(),
        )
    ).rowcount
    try:
        if consumed != 1:
            raise InvalidSignature
        agent = db.get(Agent, obj.id)
        key = Ed25519PublicKey.from_public_bytes(base64.b64decode(agent.public_key))
        key.verify(
            base64.b64decode(body.signature, validate=True), body.challenge.encode()
        )
    except (InvalidSignature, ValueError, binascii.Error):
        log(db, obj.id, "auth_failure")
        assess(db, obj)
        db.commit()
        raise HTTPException(401, "Authentication refused")
    raw = secrets.token_urlsafe(32)
    db.add(Ticket(id=digest(raw), identity=obj.id, kind="access", expires=expires(30)))
    obj.last_seen = now()
    obj.activity_reliable = True
    log(db, obj.id, "auth_success")
    db.commit()
    return {"token": raw, "expires_in": 30}


@router.get("/resource")
def resource(authorization: str = Header(default=""), db=Depends(database)):
    scheme, _, raw = authorization.partition(" ")
    ticket = db.get(Ticket, digest(raw)) if scheme == "Bearer" else None
    if not ticket or ticket.kind != "access" or ticket.expires <= now():
        db.add(
            Audit(
                actor="runtime",
                action="resource.denied",
                subject=ticket.identity if ticket else "unidentified",
            )
        )
        db.commit()
        raise HTTPException(401, "A current runtime token is required")
    obj = active_agent(db, ticket.identity)
    obj.last_seen = now()
    obj.activity_reliable = True
    log(db, obj.id, "resource_read")
    db.commit()
    return {"message": "Local demonstration resource", "identity": obj.id}


@router.post("/revoke/{identity}")
def revoke(identity: str, user=Depends(admin), db=Depends(database)):
    obj = active_agent(db, identity)
    obj.status = "Revoked"
    db.execute(delete(Ticket).where(Ticket.identity == identity))
    log(db, identity, "revoked")
    db.add(Audit(actor=user.id, action="agent.revoked", subject=identity))
    db.commit()
    return {"status": obj.status}
