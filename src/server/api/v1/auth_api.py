from datetime import UTC, datetime, timedelta
from typing import Annotated

import jwt
from fastapi import APIRouter, Depends, HTTPException, status
from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from server.core.config import settings
from server.db.session import get_session
from server.models.auth_model import Auth
from server.models.customers_model import AccountStatus, Customers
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


NOT_FOUND = "User not Found"
PASSWORD_MISMATCH = "Password MisMatched"


def create_access_token(customer_id: int) -> tuple[str, datetime]:
    now = datetime.now(UTC)
    expires_at = now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {
        "sub": str(customer_id),  # JWT spec says subject must be a string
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
    if session.get(Customers, data.customer_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "customer not found")

    auth = Auth(
        customer_id=data.customer_id,
        user_name=data.user_name,
        password=password_hash.hash(data.password),  # store only the hash
    )
    session.add(auth)
    commit_or_rollback(
        session,
        status.HTTP_409_CONFLICT,
        "username already taken or customer already signed up",
    )
    return AuthSignupResponse(status="created")


@router.post("/login", response_model=AuthLoginResponse)
def customer_login(data: LoginRequest, session: SessionDep):
    auth = session.scalars(select(Auth).where(Auth.user_name == data.user_name)).first()

    if auth is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, NOT_FOUND)

    if not password_hash.verify(data.password, auth.password):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, PASSWORD_MISMATCH)

    customer = session.get(Customers, auth.customer_id)
    if customer is None or customer.account_status != AccountStatus.ACTIVE:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "account is not active")

    access_token, expires_at = create_access_token(customer.customer_id)
    return AuthLoginResponse(access_token=access_token, token_type="bearer", expiry=expires_at)
