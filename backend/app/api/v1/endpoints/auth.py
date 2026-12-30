import uuid
from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.api.v1.dependencies import CurrentUserDep, SessionDep
from app.core.config import get_settings
from app.core.connectivity import DB_CONNECTIVITY_ERRORS, database_unavailable
from app.core.security import (
    create_access_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from app.models.refresh_token import RefreshToken
from app.models.user import User
from app.schemas.auth import RefreshRequest, Token, UserCreate, UserRead

router = APIRouter(prefix="/auth", tags=["auth"])
settings = get_settings()


def _as_utc(value: datetime) -> datetime:
    # SQLite gives back naive datetimes. Treat those as UTC so expiry checks match
    # the aware timestamps written by datetime.now(UTC).
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


async def _execute(session: AsyncSession, statement):
    try:
        return await session.execute(statement)
    except DB_CONNECTIVITY_ERRORS as exc:
        raise database_unavailable(exc) from exc


async def _commit(session: AsyncSession) -> None:
    try:
        await session.commit()
    except DB_CONNECTIVITY_ERRORS as exc:
        await session.rollback()
        raise database_unavailable(exc) from exc


def _issue_token_pair(user_id: uuid.UUID) -> tuple[Token, RefreshToken]:
    """Access JWT plus a new refresh row. The raw refresh token is not stored."""
    raw_refresh = generate_refresh_token()
    stored = RefreshToken(
        user_id=user_id,
        token_hash=hash_refresh_token(raw_refresh),
        expires_at=datetime.now(UTC) + timedelta(days=settings.refresh_token_expire_days),
    )
    token = Token(
        access_token=create_access_token(str(user_id)),
        refresh_token=raw_refresh,
    )
    return token, stored


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
async def register(data: UserCreate, session: SessionDep) -> User:
    stmt = (
        select(User.email, User.username)
        .where((User.email == data.email) | (User.username == data.username))
        .limit(1)
    )
    existing = (await _execute(session, stmt)).first()

    if existing is not None:
        if existing.email == data.email:
            raise HTTPException(status.HTTP_409_CONFLICT, "Email already registered")
        raise HTTPException(status.HTTP_409_CONFLICT, "Username already registered")

    user = User(
        email=data.email,
        username=data.username,
        hashed_password=hash_password(data.password),
    )
    session.add(user)
    try:
        await _commit(session)
    except IntegrityError as exc:
        await session.rollback()
        msg = str(exc.orig).lower()
        if "username" in msg:
            raise HTTPException(status.HTTP_409_CONFLICT, "Username already registered")
        if "email" in msg:
            raise HTTPException(status.HTTP_409_CONFLICT, "Email already registered")
        raise HTTPException(status.HTTP_409_CONFLICT, "User already exists")
    try:
        await session.refresh(user)
    except DB_CONNECTIVITY_ERRORS as exc:
        raise database_unavailable(exc) from exc
    return user


@router.post("/login", response_model=Token)
async def login(
    session: SessionDep,
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
) -> Token:
    result = await _execute(session, select(User).where(User.email == form_data.username))
    user = result.scalar_one_or_none()
    if user is None or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token, stored = _issue_token_pair(user.id)
    session.add(stored)
    await _commit(session)
    return token


@router.post("/refresh", response_model=Token)
async def refresh(data: RefreshRequest, session: SessionDep) -> Token:
    """Exchange a refresh token for a new pair.

    The presented token is revoked first (rotation). If the database drops
    before the commit, the old token stays valid and the client can retry.
    """
    result = await _execute(
        session,
        select(RefreshToken).where(RefreshToken.token_hash == hash_refresh_token(data.refresh_token)),
    )
    stored = result.scalar_one_or_none()
    if stored is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    if stored.revoked:
        # A rotated token was presented again. Revoke the rest of this user's
        # sessions so a token stolen during a flaky reconnect cannot be replayed.
        family = await _execute(
            session, select(RefreshToken).where(RefreshToken.user_id == stored.user_id)
        )
        for row in family.scalars().all():
            row.revoked = True
            session.add(row)
        await _commit(session)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token is no longer valid",
        )

    if _as_utc(stored.expires_at) <= datetime.now(UTC):
        stored.revoked = True
        session.add(stored)
        await _commit(session)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token has expired",
        )

    stored.revoked = True
    session.add(stored)
    token, replacement = _issue_token_pair(stored.user_id)
    session.add(replacement)
    await _commit(session)
    return token


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(data: RefreshRequest, session: SessionDep) -> None:
    """Revoke one refresh token. Unknown tokens still return 204 so a retry after
    a dropped response does not look like a failure.
    """
    result = await _execute(
        session,
        select(RefreshToken).where(RefreshToken.token_hash == hash_refresh_token(data.refresh_token)),
    )
    stored = result.scalar_one_or_none()
    if stored is None or stored.revoked:
        return

    stored.revoked = True
    session.add(stored)
    await _commit(session)


@router.get("/me", response_model=UserRead)
async def me(current_user: CurrentUserDep) -> User:
    return current_user
