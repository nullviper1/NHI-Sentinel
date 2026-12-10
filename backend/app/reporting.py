from collections import Counter
from datetime import datetime, timedelta
from sqlalchemy import select
from .db import Assessment, Audit, Credential, Event, Finding, Identity, now, row


def summary(db):
    identities = list(db.scalars(select(Identity)))
    latest = {}
    for a in db.scalars(select(Assessment).order_by(Assessment.at)):
        latest[a.identity] = a
    findings = list(db.scalars(select(Finding)))
    events = list(
        db.scalars(
            select(Event).where(Event.kind.in_(["auth_success", "auth_failure"]))
        )
    )
    at = now()
    soon = (datetime.fromisoformat(at) + timedelta(days=30)).isoformat()
    expiry = Counter()
    issues = []
    names = {i.id: i.name for i in identities}
    for c in db.scalars(select(Credential)):
        bucket = (
            "Unknown"
            if not c.expires
            else (
                "Expired"
                if c.expires < at
                else "Within 30 days" if c.expires <= soon else "Current"
            )
        )
        expiry[bucket] += 1
        if bucket in ("Expired", "Within 30 days"):
            issues.append(
                {"name": names[c.id], "expires": c.expires, "category": bucket}
            )
    risks = Counter(a.band for a in latest.values())
    gaps = [i.name for i in identities if not i.owner]
    metrics = {
        "Total identities": len(identities),
        "Active identities": sum(i.status == "Active" for i in identities),
        "Missing owners": len(gaps),
        "Expired credentials": expiry["Expired"],
        "High or critical": risks["High"] + risks["Critical"],
        "Open findings": sum(f.status == "Open" for f in findings),
        "Revoked identities": sum(i.status == "Revoked" for i in identities),
        "Authentication failures": sum(e.kind == "auth_failure" for e in events),
    }
    return {
        "generated": at,
        "metrics": metrics,
        "severity": risks,
        "types": Counter(i.kind for i in identities),
        "rules": Counter(f.rule for f in findings),
        "expiry": expiry,
        "activity": dict(sorted(Counter(e.at[:10] for e in events).items())),
        "workflow": Counter(f.status for f in findings),
        "ownership_gaps": gaps,
        "credential_issues": issues,
        "priority": [
            {
                "name": names[a.identity],
                "identity": a.identity,
                "score": a.score,
                "band": a.band,
            }
            for a in sorted(latest.values(), key=lambda x: -x.score)
            if a.band in ("High", "Critical")
        ],
        "audit": [
            row(a)
            for a in db.scalars(select(Audit).order_by(Audit.at.desc()).limit(20))
        ],
    }
