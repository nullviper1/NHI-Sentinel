import csv
import io
import json
import os
import secrets
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import Field, ValidationError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from .db import (
    Assessment,
    Audit,
    Credential,
    Event,
    Factor,
    Finding,
    Identity,
    ImportRecord,
    Login,
    Policy,
    Review,
    User,
    database,
    row,
)
from .governance import assess, inventory_row, save_identity
from .reporting import summary
from .runtime import router
from .schema import Configuration, Input, Inventory, ReviewInput, Text
from .security import admin, current, digest, expires, reviewer, valid_password


from .event_import import router as event_router

app = FastAPI(title="NHI-Sentinel", version="1.0")
app.include_router(router)
app.include_router(event_router)


@app.exception_handler(IntegrityError)
def conflict(request, exc):
    return JSONResponse({"detail": "Duplicate or conflicting record"}, status_code=409)


@app.middleware("http")
async def same_origin(request: Request, call_next):
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        origin = request.headers.get("origin")
        if origin and origin != str(request.base_url).rstrip("/"):
            return JSONResponse(
                {"detail": "Cross-origin submission refused"}, status_code=403
            )
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


class Credentials(Input):
    username: Text
    password: str = Field(min_length=1, max_length=256)


@app.post("/api/login")
def login(body: Credentials, response: Response, db=Depends(database)):
    u = db.get(User, body.username)
    if not u or not valid_password(body.password, u.digest):
        db.add(Audit(actor="anonymous", action="login.denied", subject="console"))
        db.commit()
        raise HTTPException(401, "Sign-in failed")
    raw = secrets.token_urlsafe(32)
    db.add(Login(id=digest(raw), user=u.id, expires=expires(3600)))
    db.add(Audit(actor=u.id, action="login", subject="console"))
    db.commit()
    response.set_cookie(
        "sentinel",
        raw,
        max_age=3600,
        httponly=True,
        samesite="strict",
        secure=os.getenv("COOKIE_SECURE") == "1",
    )
    return {"username": u.id, "role": u.role}


@app.get("/api/me")
def me(user=Depends(current)):
    return {"username": user.id, "role": user.role}


@app.post("/api/logout")
def logout(
    request: Request, response: Response, user=Depends(current), db=Depends(database)
):
    db.delete(db.get(Login, digest(request.cookies["sentinel"])))
    db.commit()
    response.delete_cookie("sentinel")
    return {"signed_out": True}


def audit(db, user, action, subject):
    db.add(Audit(actor=user.id, action=action, subject=subject))


def get(db, table, key):
    obj = db.get(table, key)
    if not obj:
        raise HTTPException(404, "Record not found")
    return obj


@app.get("/api/identities")
def identities(
    q: str = "",
    status: str = "",
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    user=Depends(current),
    db=Depends(database),
):
    stmt = select(Identity).where(Identity.name.icontains(q, autoescape=True))
    if status:
        stmt = stmt.where(Identity.status == status)
    return [
        inventory_row(db, i)
        for i in db.scalars(
            stmt.order_by(Identity.name, Identity.id).offset(offset).limit(limit)
        )
    ]


@app.post("/api/identities", status_code=201)
def create(body: Inventory, user=Depends(admin), db=Depends(database)):
    if body.source == "runtime":
        raise HTTPException(422, "Use agent enrollment for runtime records")
    i = save_identity(db, body)
    assess(db, i)
    audit(db, user, "identity.created", i.id)
    db.commit()
    return inventory_row(db, i)


@app.put("/api/identities/{key}")
def update(key: str, body: Inventory, user=Depends(admin), db=Depends(database)):
    i = get(db, Identity, key)
    if (i.source, i.source_id) != (body.source, body.source_id) or (
        i.source == "runtime" and i.status != body.status
    ):
        raise HTTPException(
            422,
            "Source identifiers are stable. Runtime lifecycle changes use revocation.",
        )
    save_identity(db, body, i)
    assess(db, i)
    audit(db, user, "identity.updated", key)
    db.commit()
    return inventory_row(db, i)


@app.get("/api/identities/{key}")
def detail(
    key: str,
    assessment_id: str | None = None,
    user=Depends(current),
    db=Depends(database),
):
    i = get(db, Identity, key)
    a = db.scalars(
        select(Assessment).filter_by(identity=key).order_by(Assessment.at.desc())
    ).first()
    if assessment_id:
        a = get(db, Assessment, assessment_id)
        if a.identity != key:
            raise HTTPException(404, "Assessment not found for identity")
    return {
        "identity": inventory_row(db, i),
        "assessment": row(a) if a else None,
        "factors": (
            [row(f) for f in db.scalars(select(Factor).filter_by(assessment=a.id))]
            if a
            else []
        ),
        "findings": [
            row(f) for f in db.scalars(select(Finding).filter_by(identity=key))
        ],
    }


@app.post("/api/assess")
def rescore(user=Depends(reviewer), db=Depends(database)):
    ids = list(db.scalars(select(Identity).order_by(Identity.id).with_for_update()))
    for i in ids:
        assess(db, i)
    audit(db, user, "assessment.batch", str(len(ids)))
    db.commit()
    return {"assessed": len(ids)}


class ImportInput(Input):
    format: str = Field(pattern="^(csv|json)$")
    content: str = Field(max_length=1000000)


@app.post("/api/imports")
def ingest(body: ImportInput, user=Depends(admin), db=Depends(database)):
    try:
        records = (
            json.loads(body.content)
            if body.format == "json"
            else list(csv.DictReader(io.StringIO(body.content), strict=True))
        )
        if not isinstance(records, list) or len(records) > 2000:
            raise ValueError()
    except (ValueError, csv.Error):
        raise HTTPException(
            422, "Expected a record array or CSV table of at most 2000 rows"
        )
    result = {"accepted": 0, "duplicates": 0, "errors": []}
    for n, item in enumerate(records, 1):
        try:
            if not isinstance(item, dict):
                raise ValueError("Expected an object")
            values = {k: (None if v == "" else v) for k, v in item.items()}
            data = Inventory.model_validate(values)
            if data.source == "runtime":
                raise ValueError("Reserved source")
            with db.begin_nested():
                i = save_identity(db, data)
                assess(db, i)
            result["accepted"] += 1
        except IntegrityError:
            result["duplicates"] += 1
        except (ValueError, ValidationError) as exc:
            result["errors"].append(
                {
                    "row": n,
                    "reason": (
                        exc.errors(include_input=False, include_context=False)[0]["msg"]
                        if isinstance(exc, ValidationError)
                        else str(exc)
                    ),
                }
            )
    db.add(ImportRecord(actor=user.id, summary=result))
    audit(db, user, "inventory.import", str(result["accepted"]))
    db.commit()
    return result


@app.get("/api/findings/{key}/reviews")
def history(key: str, user=Depends(current), db=Depends(database)):
    get(db, Finding, key)
    return [
        row(r)
        for r in db.scalars(select(Review).filter_by(finding=key).order_by(Review.at))
    ]


@app.post("/api/findings/{key}/reviews")
def review(key: str, body: ReviewInput, user=Depends(reviewer), db=Depends(database)):
    f = get(db, Finding, key)
    if body.assignee:
        assignee = get(db, User, body.assignee)
        if assignee.role == "Read-only Auditor":
            raise HTTPException(422, "Select a reviewer")
    f.status = body.status
    f.assignee = body.assignee
    db.add(Review(finding=key, reviewer=user.id, details=body.model_dump(mode="json")))
    audit(db, user, "finding.review", key)
    db.commit()
    return row(f)


@app.get("/api/records/{collection}")
def records(
    collection: str,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    user=Depends(current),
    db=Depends(database),
):
    model = {
        "findings": Finding,
        "audit": Audit,
        "activity": Event,
        "assessments": Assessment,
        "credentials": Credential,
    }.get(collection)
    if model is None:
        raise HTTPException(404, "Unknown collection")
    order = [model.at.desc(), model.id] if hasattr(model, "at") else [model.id]
    return [
        row(r)
        for r in db.scalars(select(model).order_by(*order).offset(offset).limit(limit))
    ]


@app.get("/api/policy")
def policy(user=Depends(current), db=Depends(database)):
    return row(db.scalars(select(Policy).order_by(Policy.id.desc())).first())


@app.post("/api/policy")
def configure(body: Configuration, user=Depends(admin), db=Depends(database)):
    p = Policy(config=body.model_dump(mode="json"))
    db.add(p)
    db.flush()
    audit(db, user, "policy.updated", str(p.id))
    db.commit()
    return row(p)


@app.get("/api/dashboard")
def dashboard(user=Depends(current), db=Depends(database)):
    return summary(db)


@app.get("/api/reports/{fmt}")
def report(fmt: str, user=Depends(reviewer), db=Depends(database)):
    if fmt not in ("csv", "json"):
        raise HTTPException(404, "Unknown format")
    audit(db, user, "report.exported", fmt)
    db.commit()
    data = summary(db)
    if fmt == "json":
        return data
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["Section", "Item", "Value"])
    for section, group in data.items():
        entries = (
            group.items()
            if isinstance(group, dict)
            else enumerate(group if isinstance(group, list) else [group], 1)
        )
        for k, v in entries:
            cells = [
                section,
                str(k),
                json.dumps(v, ensure_ascii=False) if isinstance(v, dict) else str(v),
            ]
            writer.writerow(
                [
                    "'" + c if c.lstrip().startswith(("=", "+", "-", "@")) else c
                    for c in cells
                ]
            )
    return Response(
        out.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=governance.csv"},
    )


dist = Path(os.getenv("FRONTEND_DIST", "../frontend/dist"))
if dist.is_dir():
    app.mount("/", StaticFiles(directory=dist, html=True), name="console")
