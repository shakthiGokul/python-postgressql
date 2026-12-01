import uuid
from datetime import UTC, datetime, timedelta
from typing import Annotated

import jwt
from fastapi import APIRouter, Depends, HTTPException, status
from pwdlib import PasswordHash
from redis import Redis, RedisError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from server.core.config import settings
from server.db.redis_client import RedisDep
from server.db.session import get_session
from server.models.auth_model import AccountStatus, Auth
from server.schemas.auth_schema import (
    AuthLoginResponse,
    AuthSignupResponse,
    LoginRequest,
    SignupRequest,
)

router = APIRouter(prefix="/auth", tags=["auth"])

SessionDep = Annotated[Session, Depends(get_session)]

# Built once at startup and shared by every request
password_hash = PasswordHash.recommended()

# Used when the username doesn't exist, so a failed login takes the same time either way
DUMMY_HASH = password_hash.hash("dummy-password-for-timing")

# One message for unknown user AND wrong password, so attackers can't tell which usernames exist
INVALID_LOGIN = "invalid username or password"

# Redis keys: one per login session, plus one set per customer listing their sessions
SESSION_KEY = "crm:session:{}"
USER_SESSIONS_KEY = "crm:user_sessions:{}"


def create_session(redis: Redis, customer_id: int) -> str:
    session_id = str(uuid.uuid4())  # version 4 = random, safe as a session ID
    session_key = SESSION_KEY.format(session_id)
    user_key = USER_SESSIONS_KEY.format(customer_id)
    ttl_seconds = settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60  # Redis expiry is in seconds

    # transaction=True: everything below is saved together or not at all,
    # so a crash can never leave a session without an expiry
    with redis.pipeline(transaction=True) as pipe:
        pipe.hset(session_key, mapping={
            "customer_id": customer_id,
            "created_at": datetime.now(UTC).isoformat(),
        })
        pipe.expire(session_key, ttl_seconds)
        pipe.sadd(user_key, session_id)  # lets "log out all devices" find every session
        pipe.expire(user_key, ttl_seconds)  # newest session expires last, so this covers all
        pipe.execute()
    return session_id


def create_access_token(customer_id: int, session_id: str) -> tuple[str, datetime]:
    now = datetime.now(UTC)
    expires_at = now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {
        "sub": str(customer_id),  # JWT spec says subject must be a string
        "sid": session_id,  # standard claim name for a session ID (OpenID Connect)
        "iat": now,
        "exp": expires_at,
    }
    token = jwt.encode(payload, settings.JWT_SECRET_KEY.get_secret_value(), algorithm=settings.JWT_ALGORITHM)
    return token, expires_at


def commit_or_rollback(session: Session, status_code: int, error_msg: str) -> None:
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(status_code, error_msg) from None


@router.post("/signup", response_model=AuthSignupResponse, status_code=status.HTTP_201_CREATED)
def customer_signup(data: SignupRequest, session: SessionDep):
    # Clear message for the common case (the unique constraint still guards against races)
    if session.scalar(select(Auth.customer_id).where(Auth.user_name == data.user_name)) is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "username already taken")

    # Only the account is created here; the database generates customer_id
    auth = Auth(
        user_name=data.user_name,
        password=password_hash.hash(data.password),  # store only the hash
    )
    session.add(auth)
    commit_or_rollback(session, status.HTTP_409_CONFLICT, "username already taken")
    return AuthSignupResponse(status="created", customer_id=auth.customer_id)


@router.post("/login", response_model=AuthLoginResponse)
def customer_login(data: LoginRequest, session: SessionDep, redis: RedisDep):
    auth = session.scalars(select(Auth).where(Auth.user_name == data.user_name)).first()

    if auth is None or not password_hash.verify(data.password, auth.password):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, INVALID_LOGIN)

    # Status lives on the account, so a user without a profile yet can still log in
    if auth.account_status != AccountStatus.ACTIVE:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "account is not active")

    # The session is created only after every check above has passed
    try:
        session_id = create_session(redis, auth.customer_id)
    except RedisError:
        # No session store means no way to log out later, so refuse instead of issuing a token
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "service temporarily unavailable") from None

    access_token, expires_at = create_access_token(auth.customer_id, session_id)
    return AuthLoginResponse(access_token=access_token, token_type="bearer", expiry=expires_at)
