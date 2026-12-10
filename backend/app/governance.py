from datetime import datetime, timedelta
from sqlalchemy import select
from .db import (
    Assessment,
    Credential,
    Event,
    Factor,
    Finding,
    Identity,
    Policy,
    now,
    row,
)
from .schema import Inventory

RULES = {
    "R1": (
        "Missing owner",
        "Medium",
        "Confirm the accountable sponsor with the source owner.",
    ),
    "R2": (
        "Expired credential",
        "High",
        "Verify the dates and coordinate credential rotation.",
    ),
    "R3": (
        "Inactive identity",
        "Medium",
        "Confirm the workload schedule and business need.",
    ),
    "R4": (
        "Privilege exceeds purpose",
        "High",
        "Review the required tier with the sponsor.",
    ),
    "R5": (
        "Repeated authentication failures",
        "High",
        "Inspect the recorded failures with the workload owner.",
    ),
}


def save_identity(db, data: Inventory, identity=None):
    fields = data.model_dump()
    credential_kind = fields.pop("credential_type")
    dates = {k: fields.pop(k) for k in ("issued", "expires")}
    for key in ("last_seen", "verified_at"):
        if fields[key]:
            fields[key] = fields[key].isoformat()
    if identity is None:
        identity = Identity(**fields)
        db.add(identity)
        db.flush()
        credential = Credential(id=identity.id)
        db.add(credential)
    else:
        for key, value in fields.items():
            setattr(identity, key, value)
        credential = db.get(Credential, identity.id)
    credential.kind = credential_kind
    for key, value in dates.items():
        setattr(credential, key, value.isoformat() if value else None)
    db.flush()
    return identity


def inventory_row(db, identity):
    c = row(db.get(Credential, identity.id))
    return {
        **row(identity),
        "credential_type": c["kind"],
        "issued": c["issued"],
        "expires": c["expires"],
    }


def assess(db, identity, at=None):
    at = at or now()
    when = datetime.fromisoformat(at)
    policy = db.scalars(select(Policy).order_by(Policy.id.desc())).first()
    cfg = policy.config
    credential = db.get(Credential, identity.id)
    expired = credential.expires < at if credential.expires else None
    age = (
        (when - datetime.fromisoformat(identity.last_seen)).total_seconds() / 86400
        if identity.last_seen and identity.activity_reliable
        else None
    )
    threshold = cfg["inactivity_days"]
    inactive = (
        min(1, max(0, (age - threshold) / threshold)) if age is not None else None
    )
    privilege = identity.privilege
    factors = {
        "Missing owner": (
            30 if not identity.owner else 0,
            {"owner": identity.owner, "source": identity.source},
        ),
        "Expired credential": (
            25 * expired if expired is not None else None,
            {"expires": credential.expires, "evaluated": at},
        ),
        "Elevated privilege": (
            25 * privilege / 4 if privilege is not None else None,
            {"tier": privilege, "maximum": 4},
        ),
        "Inactivity": (
            20 * inactive if inactive is not None else None,
            {
                "last_seen": identity.last_seen,
                "reliable": identity.activity_reliable,
                "threshold_days": threshold,
            },
        ),
    }
    score = min(100, round(sum(v for v, _ in factors.values() if v is not None), 3))
    band = ["Low", "Medium", "High", "Critical"][sum(score >= b for b in cfg["bands"])]
    assessment = Assessment(
        identity=identity.id, version=policy.id, at=at, score=score, band=band
    )
    db.add(assessment)
    db.flush()
    for name, (points, evidence) in factors.items():
        db.add(
            Factor(
                assessment=assessment.id,
                name=name,
                evidence={"points": points, "known": points is not None, **evidence},
            )
        )
    cap = cfg["purpose_caps"].get(identity.purpose)
    start = (when - timedelta(minutes=cfg["failure_window_minutes"])).isoformat()
    failures = list(
        db.scalars(
            select(Event.id).where(
                Event.identity == identity.id,
                Event.kind == "auth_failure",
                Event.at >= start,
                Event.at <= at,
            )
        )
    )
    conditions = {
        "R1": (not identity.owner, factors["Missing owner"][1]),
        "R2": (expired, factors["Expired credential"][1]),
        "R3": (age is not None and age > threshold, factors["Inactivity"][1]),
        "R4": (
            cap is not None and privilege is not None and privilege > cap,
            {"purpose": identity.purpose, "cap": cap, "tier": privilege},
        ),
        "R5": (
            len(failures) > cfg["failure_limit"],
            {
                "event_ids": failures,
                "count": len(failures),
                "start": start,
                "end": at,
                "limit": cfg["failure_limit"],
            },
        ),
    }
    for rule, (hit, evidence) in conditions.items():
        if not hit:
            continue
        existing = db.scalar(
            select(Finding).filter_by(
                identity=identity.id, rule=rule, version=policy.id
            )
        )
        if existing is None:
            title, severity, action = RULES[rule]
            db.add(
                Finding(
                    identity=identity.id,
                    rule=rule,
                    version=policy.id,
                    severity=severity,
                    description=title,
                    evidence=evidence,
                    action=action,
                    at=at,
                    status="Open",
                )
            )
    return assessment
