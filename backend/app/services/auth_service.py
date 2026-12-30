import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, col, select

from app.core.config import get_settings
from app.core.security import (
    DUMMY_PASSWORD_HASH,
    create_access_token,
    create_refresh_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from app.models import RefreshSession, User

settings = get_settings()

# --------------------------------------------------
# Application exceptions
# --------------------------------------------------


class EmailAlreadyRegistered(Exception):
    pass


class InvalidCredentials(Exception):
    pass


class InvalidRefreshSession(Exception):
    pass


# --------------------------------------------------
# Helpers
# --------------------------------------------------


def utc_now():
    return datetime.now(timezone.utc)


def revoke_refresh_family(
    session: Session,
    family_id: uuid.UUID,
):
    session.exec(
        update(RefreshSession)
        .where(
            col(RefreshSession.family_id == family_id),
            col(RefreshSession.revoked_at is None),
        )
        .values(revoked_at=utc_now())
    )


def revoke_existing_session(
    session: Session,
    raw_token: str | None,
):
    if not raw_token:
        return

    record = session.exec(
        select(RefreshSession).where(
            col(RefreshSession.token_hash == hash_refresh_token(raw_token))
        )
    ).first()

    if record:
        revoke_refresh_family(
            session,
            record.family_id,
        )


def create_refresh_session(
    session: Session,
    user_id: uuid.UUID,
    family_id: uuid.UUID,
) -> str:

    raw_token = create_refresh_token()

    record = RefreshSession(
        user_id=user_id,
        token_hash=hash_refresh_token(raw_token),
        family_id=family_id,
        expires_at=utc_now() + timedelta(days=settings.refresh_token_expire_days),
    )

    session.add(record)

    return raw_token


# --------------------------------------------------
# Registration
# --------------------------------------------------


def register_user(
    session: Session,
    username: str,
    email: str,
    password: str,
) -> User:

    user = User(
        username=username,
        email=email.strip().lower(),
        hashed_password=hash_password(password),
    )

    session.add(user)

    try:
        session.commit()
        session.refresh(user)

    except IntegrityError:
        session.rollback()
        raise EmailAlreadyRegistered()

    return user


# --------------------------------------------------
# Login
# --------------------------------------------------


def authenticate_user(
    session: Session,
    email: str,
    password: str,
) -> User:

    user = session.exec(select(User).where(User.email == email.strip().lower())).first()

    password_hash = user.hashed_password if user else DUMMY_PASSWORD_HASH

    valid_password = verify_password(
        password,
        password_hash,
    )

    if not user or not valid_password or not user.is_active:
        raise InvalidCredentials()

    return user


def create_user_session(
    session: Session,
    user: User,
    existing_refresh_token: str | None = None,
) -> tuple[str, str]:

    # Revoke an existing browser session if applicable.
    revoke_existing_session(
        session,
        existing_refresh_token,
    )

    family_id = uuid.uuid4()

    refresh_token = create_refresh_session(
        session,
        user.id,
        family_id,
    )

    access_token = create_access_token(user.id)

    session.commit()

    return access_token, refresh_token


# --------------------------------------------------
# Refresh
# --------------------------------------------------


def rotate_refresh_session(
    session: Session,
    raw_token: str,
) -> tuple[str, str]:

    token_hash = hash_refresh_token(raw_token)

    record = session.exec(
        select(RefreshSession)
        .where(RefreshSession.token_hash == token_hash)
        .with_for_update()
    ).first()

    if not record:
        raise InvalidRefreshSession()

    # A revoked token being presented again indicates
    # possible token reuse.
    if record.revoked_at is not None:
        revoke_refresh_family(
            session,
            record.family_id,
        )

        session.commit()

        raise InvalidRefreshSession()

    now = utc_now()

    if record.expires_at <= now:
        session.exec(
            update(RefreshSession)
            .where(col(RefreshSession.id == record.id))
            .values(revoked_at=now)
        )

        session.commit()

        raise InvalidRefreshSession()

    # Atomically consume the old refresh token.
    result = session.exec(
        update(RefreshSession)
        .where(
            col(RefreshSession.id == record.id),
            col(RefreshSession.revoked_at is None),
        )
        .values(revoked_at=now)
    )

    if result.rowcount != 1:
        revoke_refresh_family(
            session,
            record.family_id,
        )

        session.commit()

        raise InvalidRefreshSession()

    user = session.get(User, record.user_id)

    if not user or not user.is_active:
        revoke_refresh_family(
            session,
            record.family_id,
        )

        session.commit()

        raise InvalidRefreshSession()

    # Issue the replacement refresh token in the same family.
    new_refresh_token = create_refresh_session(
        session,
        user.id,
        record.family_id,
    )

    new_access_token = create_access_token(user.id)

    session.commit()

    return new_access_token, new_refresh_token


# --------------------------------------------------
# Logout
# --------------------------------------------------


def revoke_user_session(
    session: Session,
    raw_token: str | None,
):
    if not raw_token:
        return

    record = session.exec(
        select(RefreshSession).where(
            RefreshSession.token_hash == hash_refresh_token(raw_token)
        )
    ).first()

    if record:
        revoke_refresh_family(
            session,
            record.family_id,
        )

        session.commit()
