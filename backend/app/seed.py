"""Initialize synthetic demonstration records. Run after alembic upgrade head."""

import os
import secrets
from datetime import datetime, timedelta, timezone
from sqlalchemy import select
from .db import Event, Identity, Policy, Role, Rule, Session, User
from .governance import RULES, assess, save_identity
from .schema import Configuration, Inventory
from .security import password_hash

def initialize(db, at):
    if db.get(Policy, 1) is None:
        db.add(Policy(config=Configuration().model_dump(mode="json")))
        for rid, (title, _, _) in RULES.items():
            db.add(Rule(id=rid, title=title))
    for name, role in [
        ("admin", "Administrator"),
        ("analyst", "Security Analyst"),
        ("auditor", "Read-only Auditor"),
    ]:
        if not db.get(Role, role):
            db.add(Role(id=role))
            db.flush()
        if not db.get(User, name):
            password = os.getenv(
                "DEMO_" + name.upper() + "_PASSWORD"
            ) or secrets.token_urlsafe(18)
            if len(password) < 12:
                raise ValueError(
                    "Choose demonstration passwords of at least 12 characters"
                )
            db.add(User(id=name, role=role, digest=password_hash(password)))
            if not os.getenv("DEMO_" + name.upper() + "_PASSWORD"):
                print(f"Development-only account {name}: {password}")
    db.flush()
    for n in range(100):
        case = n % 10
        source_id = f"fixture-{n:03}"
        if db.scalar(
            select(Identity).filter_by(source="synthetic", source_id=source_id)
        ):
            continue
        workload = [
            "ledger",
            "archive",
            "inventory",
            "insights",
            "catalog",
            "metrics",
            "backup",
            "billing",
            "warehouse",
            "delivery",
        ][case]
        obj = save_identity(
            db,
            Inventory(
                source="synthetic",
                source_id=source_id,
                name=f"{workload}-{n:03}",
                kind=[
                    "AI agent",
                    "Service account",
                    "Bot",
                    "Application",
                    "Automation workload",
                    "API integration",
                ][n % 6],
                owner=(
                    None
                    if case in (1, 8)
                    else ["Platform", "Finance", "Analytics"][n % 3]
                ),
                department="Engineering",
                purpose="Reporting",
                privilege=4 if case in (4, 8) else 1,
                status="Revoked" if case == 7 else "Active",
                credential_type="Certificate",
                issued=at - timedelta(days=120),
                expires=at + timedelta(days=-1 if case in (2, 8) else 10 + n),
                last_seen=(
                    None
                    if case == 6
                    else at - timedelta(days=65 if case in (3, 8) else 1)
                ),
                verified_at=at,
            ),
        )
        if case == 5:
            for j in range(4):
                db.add(
                    Event(
                        identity=obj.id,
                        kind="auth_failure",
                        source="synthetic",
                        source_id=f"{n}-{j}",
                        at=(at - timedelta(minutes=j + 1)).isoformat(),
                    )
                )
        else:
            if obj.last_seen:
                db.add(
                    Event(
                        identity=obj.id,
                        kind="auth_success",
                        source="synthetic",
                        source_id=f"{n}-seen",
                        at=obj.last_seen,
                    )
                )
        assess(db, obj, at.isoformat())
    db.commit()


if __name__ == "__main__":
    if os.getenv("DEMO_MODE") != "1":
        raise SystemExit("Set DEMO_MODE=1 to initialize local synthetic data")
    with Session() as db:
        initialize(db, datetime.now(timezone.utc))
