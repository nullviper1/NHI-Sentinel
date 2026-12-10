import base64
import csv
from pathlib import Path
import json
from datetime import datetime, timedelta, timezone

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select, func
from sqlalchemy.orm import sessionmaker
from app.db import Base, Finding, Identity, Session, Ticket, database
from app.main import app
from app.seed import initialize
from app.security import digest


@pytest.fixture(scope="module")
def lab(tmp_path_factory):
    path = tmp_path_factory.mktemp("db") / "test.db"
    eng = create_engine(
        "sqlite:///" + str(path), connect_args={"check_same_thread": False}
    )
    Base.metadata.create_all(eng)
    sessions = sessionmaker(eng)
    import os, secrets

    password = secrets.token_urlsafe(16)
    with pytest.MonkeyPatch.context() as env:
        for role in ("ADMIN", "ANALYST", "AUDITOR"):
            env.setenv("DEMO_" + role + "_PASSWORD", password)
        with sessions() as db:
            initialize(db, datetime.now(timezone.utc))

        def override():
            with sessions() as db:
                yield db

        app.dependency_overrides[database] = override
        yield sessions, password, eng
        app.dependency_overrides.clear()
        eng.dispose()


@pytest.fixture
def client(lab):
    with TestClient(app) as c:
        assert (
            c.post(
                "/api/login", json={"username": "admin", "password": lab[1]}
            ).status_code
            == 200
        )
        yield c


def test_access(lab):
    with TestClient(app) as c:
        assert c.get("/api/dashboard").status_code == 401
        assert (
            c.post(
                "/api/login", json={"username": "admin", "password": "wrong"}
            ).status_code
            == 401
        )
        c.post("/api/login", json={"username": "auditor", "password": lab[1]})
        assert c.get("/api/dashboard").status_code == 200
        assert c.get("/api/reports/csv").status_code == 403
        assert c.post("/api/assess").status_code == 403
        assert c.post("/api/logout").status_code == 200
        assert c.get("/api/me").status_code == 401


def test_labelled_scenarios(client, lab):
    manifest = Path(__file__).resolve().parents[2] / "fixtures" / "expected-labels.csv"
    with manifest.open(encoding="utf-8-sig") as stream:
        labels = {r["source_id"]: set(r["expected_rules"].split()) for r in csv.DictReader(stream)}
    assert len(labels) == 100
    data = client.get("/api/dashboard").json()
    assert data["metrics"] == {
        "Total identities": 100,
        "Active identities": 90,
        "Missing owners": 20,
        "Expired credentials": 20,
        "High or critical": 10,
        "Open findings": 90,
        "Revoked identities": 10,
        "Authentication failures": 40,
    }
    with lab[0]() as db:
        records = list(
            db.scalars(select(Identity).where(Identity.source == "synthetic"))
        )
        for rule in ["R1", "R2", "R3", "R4", "R5"]:
            tp = fp = fn = tn = 0
            for i in records:
                expected = rule in labels[i.source_id]
                found = (
                    db.scalar(select(Finding.id).filter_by(identity=i.id, rule=rule))
                    is not None
                )
                tp += found and expected
                fp += found and not expected
                fn += not found and expected
                tn += not found and not expected
            precision = tp / (tp + fp)
            recall = tp / (tp + fn)
            print(
                rule,
                dict(
                    tp=tp,
                    fp=fp,
                    fn=fn,
                    tn=tn,
                    precision=precision,
                    recall=recall,
                    f1=2 * precision * recall / (precision + recall),
                ),
            )
            assert fp == fn == 0 and tp > 0
    assert client.post("/api/assess").json() == {"assessed": 100}
    assert client.get("/api/dashboard").json()["metrics"]["Open findings"] == 90


def test_imports_and_worked_example(client):
    record = dict(
        source="lab",
        source_id="single",
        name="Worked example",
        kind="Bot",
        purpose="Deployment",
        privilege=2,
        expires="2099-01-01T00:00:00Z",
    )
    i = client.post("/api/identities", json=record)
    assert i.status_code == 201
    detail = client.get("/api/identities/" + i.json()["id"]).json()
    assert detail["assessment"]["score"] == 42.5
    assert (
        next(f for f in detail["factors"] if f["name"] == "Inactivity")["evidence"][
            "points"
        ]
        is None
    )
    assert client.post("/api/identities", json=record).status_code == 409
    assert (
        client.post("/api/identities", json={**record, "expires": "bad"}).status_code
        == 422
    )
    r = client.post(
        "/api/imports",
        json={"format": "json", "content": json.dumps([record, {"kind": "Unknown"}])},
    ).json()
    assert r["duplicates"] == 1 and len(r["errors"]) == 1
    r = client.post(
        "/api/imports",
        json={
            "format": "csv",
            "content": "source,source_id,name,kind,purpose\nlab,csv1,New,Bot,Reporting\nlab,csv2,Bad,Other,Reporting",
        },
    ).json()
    assert r["accepted"] == 1 and len(r["errors"]) == 1
    event = {
        "source": "fixture",
        "source_id": "observation1",
        "identity": i.json()["id"],
        "kind": "auth_failure",
        "at": datetime.now(timezone.utc).isoformat(),
    }
    assert client.post(
        "/api/event-imports", json={"events": [event, event]}
    ).json() == {"accepted": 1, "duplicates": 1}


def test_review_and_audit(client, lab):
    f = client.get("/api/records/findings?limit=1").json()[0]
    route = "/api/findings/" + f["id"] + "/reviews"
    note = dict(
        status="Exception Accepted",
        assignee="analyst",
        note="Owner confirmed scheduled recovery",
        review_date=(datetime.now(timezone.utc) + timedelta(days=7)).isoformat(),
    )
    assert client.post(route, json={**note, "review_date": None}).status_code == 422
    assert client.post(route, json=note).json()["assignee"] == "analyst"
    assert client.get(route).json()[0]["details"]["note"] == note["note"]
    assert "finding.review" in [
        a["action"] for a in client.get("/api/records/audit").json()
    ]
    assert client.get("/api/reports/csv").status_code == 200
    fresh = create_engine(lab[2].url)
    with fresh.connect() as c:
        assert c.scalar(select(func.count()).select_from(Identity)) >= 100
    fresh.dispose()


def test_runtime(client, lab):
    key = Ed25519PrivateKey.generate()
    b64 = lambda value: base64.b64encode(value).decode()
    body = dict(
        source_id="demo-agent",
        sponsor="QA",
        public_key=b64(key.public_key().public_bytes_raw()),
    )
    identity = client.post("/api/runtime/agents", json=body).json()["identity"]
    assert client.get("/api/identities/" + identity).json()["identity"]["owner"] == "QA"

    def challenge():
        return client.post("/api/runtime/challenge/" + identity).json()["challenge"]

    def issue(ch, signer):
        return client.post(
            "/api/runtime/token",
            json={
                "identity": identity,
                "challenge": ch,
                "signature": b64(signer.sign(ch.encode())),
            },
        )

    assert issue(challenge(), Ed25519PrivateKey.generate()).status_code == 401

    def expire(raw):
        with lab[0]() as db:
            db.get(Ticket, digest(raw)).expires = datetime.now(timezone.utc).isoformat()
            db.commit()

    stale = challenge()
    expire(stale)
    assert issue(stale, key).status_code == 401
    ch = challenge()
    issued = issue(ch, key).json()
    assert issued["expires_in"] == 30
    assert issue(ch, key).status_code == 401

    def access(token):
        return client.get(
            "/api/runtime/resource", headers={"Authorization": "Bearer " + token}
        ).status_code

    assert access(issued["token"]) == 200
    expire(issued["token"])
    assert access(issued["token"]) == 401
    second = issue(challenge(), key).json()["token"]
    assert second != issued["token"]
    assert client.post("/api/runtime/revoke/" + identity).status_code == 200
    assert access(second) == 401
    assert client.post("/api/runtime/challenge/" + identity).status_code == 403
    assert (
        client.get("/api/identities/" + identity).json()["identity"]["status"]
        == "Revoked"
    )


def test_policy_and_unreliable_observations(client):
    old = client.get("/api/policy").json()
    config = dict(old["config"], inactivity_days=21)
    new = client.post("/api/policy", json=config)
    assert new.status_code == 200 and new.json()["id"] > old["id"]
    body = dict(
        source="qa",
        source_id="unreliable",
        name="Unverified date",
        kind="Bot",
        purpose="Reporting",
        activity_reliable=False,
        last_seen="2020-01-01T00:00:00Z",
    )
    result = client.post("/api/identities", json=body)
    detail = client.get("/api/identities/" + result.json()["id"]).json()
    assert detail["assessment"]["version"] == new.json()["id"]
    assert (
        next(f for f in detail["factors"] if f["name"] == "Inactivity")["evidence"][
            "known"
        ]
        is False
    )
    assert "R3" not in [f["rule"] for f in detail["findings"]]


def test_analyst_permissions_and_session_expiry(lab):
    from app.db import Login

    with TestClient(app) as c:
        c.post("/api/login", json={"username": "analyst", "password": lab[1]})
        assert c.get("/api/reports/csv").status_code == 200
        assert c.post("/api/policy", json={}).status_code == 403
        assert c.post("/api/runtime/revoke/unknown").status_code == 403
        assert (
            c.post(
                "/api/assess", headers={"Origin": "https://unrelated.invalid"}
            ).status_code
            == 403
        )
        raw = c.cookies.get("sentinel")
        with lab[0]() as db:
            db.get(Login, digest(raw)).expires = "2000-01-01T00:00:00+00:00"
            db.commit()
        assert c.get("/api/dashboard").status_code == 401


def test_credential_and_inactivity_boundaries(lab):
    from app.governance import save_identity, assess
    from app.schema import Inventory

    at = datetime(2025, 1, 31, tzinfo=timezone.utc)
    with lab[0]() as db:
        from app.db import Policy

        config = db.scalars(select(Policy).order_by(Policy.id.desc())).first().config
        identity = save_identity(
            db,
            Inventory(
                source="boundary",
                source_id="equal",
                name="Equality",
                kind="Bot",
                owner="QA",
                purpose="Reporting",
                privilege=0,
                expires=at,
                last_seen=at - timedelta(days=config["inactivity_days"]),
            ),
        )
        result = assess(db, identity, at.isoformat())
        assert result.score == 0
        assert not list(db.scalars(select(Finding).filter_by(identity=identity.id)))
