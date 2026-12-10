import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from fastapi import Cookie, Depends, HTTPException
from .db import Login, User, database, now


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def expires(seconds):
    return (datetime.now(timezone.utc) + timedelta(seconds=seconds)).isoformat()


def password_hash(password, salt=None):
    salt = salt or secrets.token_hex(16)
    hashed = hashlib.scrypt(
        password.encode(),
        salt=bytes.fromhex(salt),
        n=2**15,
        r=8,
        p=1,
        maxmem=64 * 1024**2,
    )
    return salt + "." + hashed.hex()


def valid_password(password, stored):
    return hmac.compare_digest(password_hash(password, stored.split(".")[0]), stored)


def current(sentinel: str | None = Cookie(None), db=Depends(database)):
    session = db.get(Login, digest(sentinel)) if sentinel else None
    if not session or session.expires <= now():
        raise HTTPException(401, "Sign in required")
    return db.get(User, session.user)


def allow(*roles):
    def check(user=Depends(current)):
        if user.role not in roles:
            raise HTTPException(403, "Your role cannot perform this operation")
        return user

    return check


admin = allow("Administrator")
reviewer = allow("Administrator", "Security Analyst")
