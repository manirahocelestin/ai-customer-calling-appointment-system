"""One-time administrator bootstrap and database-backed browser sessions."""
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import os
import secrets
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .database import get_db
from .models import Company, LoginAttempt, User, UserSession
from .schemas import AdminSetupIn, LoginIn

router = APIRouter(prefix="/api/auth", tags=["authentication"])
COOKIE_NAME = "callpilot_session"
SESSION_DAYS = 8
MAX_FAILURES = 5
LOCKOUT_MINUTES = 15


def _password_hash(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return f"scrypt$16384$8$1${salt.hex()}${digest.hex()}"


def _verify_password(password: str, encoded: str) -> bool:
    try:
        algorithm, n, r, p, salt_hex, digest_hex = encoded.split("$")
        if algorithm != "scrypt":
            return False
        digest = hashlib.scrypt(password.encode("utf-8"), salt=bytes.fromhex(salt_hex), n=int(n), r=int(r), p=int(p), dklen=len(bytes.fromhex(digest_hex)))
        return hmac.compare_digest(digest.hex(), digest_hex)
    except (ValueError, TypeError):
        return False


def _identifier_hash(value: str) -> str:
    return hashlib.sha256(value.strip().casefold().encode("utf-8")).hexdigest()


_DUMMY_PASSWORD_HASH = _password_hash(secrets.token_urlsafe(32))


def _user_response(user: User) -> dict:
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "firstName": user.first_name,
        "lastName": user.last_name,
        "role": user.role,
        "companyId": user.company_id,
        "isActive": user.is_active,
        "forcePasswordChange": user.force_password_change,
        "lastLoginAt": user.last_login_at.isoformat() if user.last_login_at else None,
    }


def require_user(request: Request, db: Session = Depends(get_db)) -> User:
    raw = request.cookies.get(COOKIE_NAME)
    if not raw:
        raise HTTPException(401, "Sign in to continue")
    token_hash = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    session = db.scalar(select(UserSession).where(UserSession.token_hash == token_hash))
    now = datetime.now(timezone.utc)
    if not session or session.expires_at <= now:
        if session:
            db.delete(session)
            db.commit()
        raise HTTPException(401, "Your session has expired. Please sign in again.")
    user = db.get(User, session.user_id)
    if not user or not user.is_active:
        db.delete(session)
        db.commit()
        raise HTTPException(401, "This account is unavailable. Please contact an administrator.")
    return user


@router.get("/setup-status")
def setup_status(db: Session = Depends(get_db)):
    return {"administratorRequired": db.scalar(select(func.count(User.id))) == 0}


@router.post("/setup", status_code=201)
def setup_admin(body: AdminSetupIn, request: Request, response: Response, db: Session = Depends(get_db)):
    setup_token = os.getenv("ADMIN_SETUP_TOKEN", "")
    if not setup_token:
        raise HTTPException(503, "Administrator setup is disabled. Configure ADMIN_SETUP_TOKEN on the backend first.")
    if not hmac.compare_digest(body.setupToken, setup_token):
        raise HTTPException(403, "The administrator setup token is invalid.")
    # Serialize first-run requests so simultaneous setup calls cannot create two initial admins.
    db.execute(select(func.pg_advisory_xact_lock(731942105)))
    if db.scalar(select(func.count(User.id))) != 0:
        raise HTTPException(409, "Administrator setup has already been completed")
    company = Company(id=str(uuid4()), name=body.companyName.strip())
    user = User(
        id=str(uuid4()), company_id=company.id, username=body.username.strip(), email=str(body.email).lower(),
        first_name=body.firstName.strip(), last_name=body.lastName.strip(), password_hash=_password_hash(body.password),
        role="Company Administrator", is_active=True,
    )
    db.add_all([company, user])
    db.flush()
    _issue_session(user, response, request, db)
    db.commit()
    return {"user": _user_response(user)}


def _issue_session(user: User, response: Response, request: Request, db: Session, remember: bool = True):
    raw = secrets.token_urlsafe(48)
    lifetime = timedelta(days=SESSION_DAYS) if remember else timedelta(hours=12)
    row = UserSession(id=str(uuid4()), user_id=user.id, token_hash=hashlib.sha256(raw.encode("utf-8")).hexdigest(), expires_at=datetime.now(timezone.utc) + lifetime)
    db.add(row)
    response.set_cookie(
        COOKIE_NAME, raw, max_age=int(lifetime.total_seconds()), httponly=True,
        secure=request.url.scheme == "https" or os.getenv("COOKIE_SECURE", "false").lower() == "true", samesite="lax", path="/",
    )


@router.post("/login")
def login(body: LoginIn, request: Request, response: Response, db: Session = Depends(get_db)):
    identifier = body.identifier.strip()
    key = _identifier_hash(identifier)
    attempt = db.get(LoginAttempt, key)
    remote_host = request.client.host if request.client else "unknown"
    ip_key = hashlib.sha256(("ip:" + remote_host).encode("utf-8")).hexdigest()
    ip_attempt = db.get(LoginAttempt, ip_key)
    now = datetime.now(timezone.utc)
    if any(row and row.locked_until and row.locked_until > now for row in (attempt, ip_attempt)):
        raise HTTPException(429, "Too many sign-in attempts. Try again in 15 minutes.")
    user = db.scalar(select(User).where((func.lower(User.username) == identifier.lower()) | (func.lower(User.email) == identifier.lower())))
    password_matches = _verify_password(body.password, user.password_hash if user else _DUMMY_PASSWORD_HASH)
    if not user or not password_matches or not user.is_active:
        for row, row_key in ((attempt, key), (ip_attempt, ip_key)):
            if not row:
                row = LoginAttempt(identifier_hash=row_key, failed_count=0)
                db.add(row)
            row.failed_count += 1
            if row.failed_count >= MAX_FAILURES:
                row.locked_until = now + timedelta(minutes=LOCKOUT_MINUTES)
                row.failed_count = 0
        db.commit()
        raise HTTPException(401, "The username/email or password is incorrect.")
    if attempt:
        db.delete(attempt)
    if ip_attempt:
        db.delete(ip_attempt)
    user.last_login_at = now
    _issue_session(user, response, request, db, body.rememberMe)
    db.commit()
    return {"user": _user_response(user)}


@router.get("/me")
def me(user: User = Depends(require_user)):
    return {"user": _user_response(user)}


@router.post("/logout", status_code=204)
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    raw = request.cookies.get(COOKIE_NAME)
    if raw:
        token_hash = hashlib.sha256(raw.encode("utf-8")).hexdigest()
        session = db.scalar(select(UserSession).where(UserSession.token_hash == token_hash))
        if session:
            db.delete(session)
            db.commit()
    response.delete_cookie(COOKIE_NAME, httponly=True, secure=request.url.scheme == "https" or os.getenv("COOKIE_SECURE", "false").lower() == "true", samesite="lax", path="/")
