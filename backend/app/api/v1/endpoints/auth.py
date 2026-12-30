from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Request,
    Response,
)
from fastapi.responses import JSONResponse
from sqlmodel import Session

from app.api.v1.cookies import (
    clear_refresh_cookie,
    set_refresh_cookie,
)
from app.api.v1.dependencies import get_current_user
from app.core.config import get_settings
from app.core.database import get_session
from app.models import User
from app.schemas.auth import (
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from app.services import auth_service
from app.services.auth_service import (
    EmailAlreadyRegistered,
    InvalidCredentials,
    InvalidRefreshSession,
)

settings = get_settings()


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


def create_token_response(access_token: str):
    return TokenResponse(
        access_token=access_token,
        expires_in=settings.access_token_expire_minutes * 60,
    )


# --------------------------------------------------
# Register
# --------------------------------------------------


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=201,
)
def register(
    data: RegisterRequest,
    session: Session = Depends(get_session),
):

    try:
        user = auth_service.register_user(
            session,
            username=data.username,
            email=str(data.email),
            password=data.password,
        )

    except EmailAlreadyRegistered:
        raise HTTPException(
            status_code=409,
            detail="Email already registered",
        )

    return UserResponse(
        id=user.id,
        username=user.username,
        email=user.email,
    )


# --------------------------------------------------
# Login
# --------------------------------------------------


@router.post(
    "/login",
    response_model=TokenResponse,
)
def login(
    data: LoginRequest,
    request: Request,
    response: Response,
    session: Session = Depends(get_session),
):

    try:
        user = auth_service.authenticate_user(
            session,
            email=str(data.email),
            password=data.password,
        )

    except InvalidCredentials:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password",
        )

    access_token, refresh_token = auth_service.create_user_session(
        session,
        user,
        existing_refresh_token=request.cookies.get("refresh_token"),
    )

    set_refresh_cookie(response, refresh_token)

    return create_token_response(access_token)


# --------------------------------------------------
# Refresh
# --------------------------------------------------


@router.post(
    "/refresh",
    response_model=TokenResponse,
)
def refresh(
    request: Request,
    session: Session = Depends(get_session),
):

    refresh_token = request.cookies.get("refresh_token")

    if not refresh_token:
        response = JSONResponse(
            status_code=401,
            content={"detail": "Session expired"},
            headers={"Cache-Control": "no-store"},
        )

        clear_refresh_cookie(response)

        return response

    try:
        access_token, new_refresh_token = auth_service.rotate_refresh_session(
            session,
            refresh_token,
        )

    except InvalidRefreshSession:
        response = JSONResponse(
            status_code=401,
            content={"detail": "Session expired"},
            headers={"Cache-Control": "no-store"},
        )

        clear_refresh_cookie(response)

        return response

    response = JSONResponse(
        content=create_token_response(access_token).model_dump(),
        headers={"Cache-Control": "no-store"},
    )

    set_refresh_cookie(response, new_refresh_token)

    return response


# --------------------------------------------------
# Logout
# --------------------------------------------------


@router.post("/logout", status_code=204)
def logout(
    request: Request,
    session: Session = Depends(get_session),
):

    auth_service.revoke_user_session(
        session,
        request.cookies.get("refresh_token"),
    )

    response = Response(status_code=204)

    clear_refresh_cookie(response)

    return response


# --------------------------------------------------
# Current user
# --------------------------------------------------


@router.get(
    "/me",
    response_model=UserResponse,
)
def get_me(
    user: User = Depends(get_current_user),
):
    return UserResponse(
        id=user.id,
        username=user.username,
        email=user.email,
    )
