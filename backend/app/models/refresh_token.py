import uuid
from datetime import UTC, datetime

from sqlmodel import Field, SQLModel


class RefreshToken(SQLModel, table=True):
    """Stored server-side so a refresh token can be rotated and revoked.

    Only the hash is kept. The raw token is returned once, at login or refresh.
    """

    __tablename__ = "refresh_tokens"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    user_id: uuid.UUID = Field(foreign_key="users.id", index=True)
    token_hash: str = Field(unique=True, index=True, max_length=64)
    expires_at: datetime
    revoked: bool = Field(default=False)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
