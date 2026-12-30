import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime
from sqlmodel import Field, SQLModel


def utc_now():
    return datetime.now(timezone.utc)


class RefreshSession(SQLModel, table=True):
    id: uuid.UUID = Field(
        default_factory=uuid.uuid4,
        primary_key=True,
    )

    user_id: uuid.UUID = Field(
        foreign_key="user.id",
        index=True,
    )

    token_hash: str = Field(
        unique=True,
        index=True,
    )

    family_id: uuid.UUID = Field(index=True)

    created_at: datetime = Field(
        default_factory=utc_now,
        sa_type=DateTime(timezone=True),
    )

    expires_at: datetime = Field(
        sa_type=DateTime(timezone=True),
    )

    revoked_at: datetime | None = Field(
        default=None,
        sa_type=DateTime(timezone=True),
    )
