import os
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import (
    Column,
    Boolean,
    ForeignKey,
    Integer,
    JSON,
    String,
    UniqueConstraint,
    create_engine,
    event,
)
from sqlalchemy.orm import declarative_base, sessionmaker

Base = declarative_base()
url = os.getenv("DATABASE_URL", "sqlite:///sentinel.db")
engine = create_engine(
    url, connect_args={"check_same_thread": False} if url.startswith("sqlite") else {}
)
if url.startswith("sqlite"):

    @event.listens_for(engine, "connect")
    def foreign_keys(conn, _):
        conn.execute("PRAGMA foreign_keys=ON")


Session = sessionmaker(engine, expire_on_commit=False)


def now():
    return datetime.now(timezone.utc).isoformat()


def pk():
    return Column(String, primary_key=True, default=lambda: str(uuid4()))


def field():
    return Column(String, nullable=False)


def ref(table):
    return Column(String, ForeignKey(table + ".id"), nullable=False, index=True)


class Role(Base):
    __tablename__ = "roles"
    id = Column(String, primary_key=True)


class User(Base):
    __tablename__ = "users"
    id = Column(String, primary_key=True)
    role = ref("roles")
    digest = field()


class Login(Base):
    __tablename__ = "admin_sessions"
    id = Column(String, primary_key=True)
    user = ref("users")
    expires = field()


class Identity(Base):
    __tablename__ = "identities"
    __table_args__ = (UniqueConstraint("source", "source_id"),)
    id = pk()
    source = field()
    source_id = field()
    name = field()
    kind = field()
    owner = Column(String)
    department = Column(String)
    purpose = field()
    environment = field()
    privilege = Column(Integer)
    status = field()
    last_seen = Column(String)
    activity_reliable = Column(Boolean, nullable=False, default=True)
    verified_at = Column(String)
    created = Column(String, default=now)
    updated = Column(String, default=now, onupdate=now)


class Credential(Base):
    __tablename__ = "credentials"
    id = Column(String, ForeignKey("identities.id"), primary_key=True)
    kind = field()
    issued = Column(String)
    expires = Column(String)


class Agent(Base):
    __tablename__ = "agents"
    id = Column(String, ForeignKey("identities.id"), primary_key=True)
    public_key = field()


class Ticket(Base):
    __tablename__ = "runtime_tickets"
    id = Column(String, primary_key=True)
    identity = ref("identities")
    kind = field()
    expires = field()


class Event(Base):
    __tablename__ = "events"
    __table_args__ = (UniqueConstraint("source", "source_id"),)
    id = pk()
    identity = ref("identities")
    source = field()
    source_id = field()
    kind = field()
    at = Column(String, nullable=False, index=True)


class Policy(Base):
    __tablename__ = "policies"
    id = Column(Integer, primary_key=True)
    config = Column(JSON, nullable=False)


class Rule(Base):
    __tablename__ = "rules"
    id = Column(String, primary_key=True)
    title = field()


class Assessment(Base):
    __tablename__ = "assessments"
    id = pk()
    identity = ref("identities")
    version = Column(Integer, ForeignKey("policies.id"), nullable=False)
    at = Column(String, index=True, nullable=False)
    score = Column(JSON, nullable=False)
    band = field()


class Factor(Base):
    __tablename__ = "factors"
    id = pk()
    assessment = ref("assessments")
    name = field()
    evidence = Column(JSON, nullable=False)


class Finding(Base):
    __tablename__ = "findings"
    __table_args__ = (UniqueConstraint("identity", "rule", "version"),)
    id = pk()
    identity = ref("identities")
    rule = ref("rules")
    version = Column(Integer, ForeignKey("policies.id"), nullable=False)
    severity = field()
    description = field()
    evidence = Column(JSON)
    action = field()
    at = field()
    assignee = Column(String)
    status = field()


class Review(Base):
    __tablename__ = "reviews"
    id = pk()
    finding = ref("findings")
    reviewer = ref("users")
    details = Column(JSON)
    at = Column(String, default=now)


class Audit(Base):
    __tablename__ = "audit"
    id = pk()
    actor = field()
    action = field()
    subject = field()
    at = Column(String, default=now, index=True)


class ImportRecord(Base):
    __tablename__ = "imports"
    id = pk()
    actor = field()
    summary = Column(JSON)
    at = Column(String, default=now)


def row(obj):
    return {c.name: getattr(obj, c.name) for c in obj.__table__.columns}


def database():
    with Session() as session:
        yield session
