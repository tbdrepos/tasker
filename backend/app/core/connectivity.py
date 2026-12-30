from fastapi import HTTPException, status
from sqlalchemy.exc import InterfaceError, OperationalError

# Connection drops, refused handshakes, and pool invalidation.
# Kept separate from credential errors so a blip is not treated as a logout.
DB_CONNECTIVITY_ERRORS = (OperationalError, InterfaceError, TimeoutError, ConnectionError)


def database_unavailable(exc: BaseException) -> HTTPException:
    """Map a lost database connection to 503.

    Callers should raise this with ``from exc``. Clients keep the access
    and refresh tokens and retry; only a real auth failure should force login.
    """
    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="Cannot reach the database. Check your connection and retry.",
    )
