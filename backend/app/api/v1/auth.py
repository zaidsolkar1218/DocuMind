from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.csrf import validate_request_origin
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_access_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.database.session import get_db_session
from app.models import RefreshToken, User
from app.schemas.auth import AuthResponse, LoginRequest, UserCreate, UserResponse

router = APIRouter(prefix="/auth", tags=["auth"])


def _as_utc(value: datetime) -> datetime:
    """Normalize database timestamps without changing an aware instant."""

    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


bearer = HTTPBearer(auto_error=False)


def set_refresh_cookie(response: Response, raw_token: str) -> None:
    settings = get_settings()
    response.set_cookie(
        key=settings.refresh_cookie_name,
        value=raw_token,
        max_age=settings.refresh_token_days * 86400,
        httponly=True,
        secure=settings.secure_cookies,
        samesite="lax",
        path=f"{settings.api_v1_prefix}/auth",
    )


def clear_refresh_cookie(response: Response) -> None:
    settings = get_settings()
    response.delete_cookie(
        key=settings.refresh_cookie_name,
        path=f"{settings.api_v1_prefix}/auth",
    )


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    session: AsyncSession = Depends(get_db_session),
) -> User:
    if not credentials or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )

    user_id = decode_access_token(credentials.credentials)

    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token.",
        )

    user = await session.get(User, user_id)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account not found.",
        )

    return user


async def issue_session(
    session: AsyncSession,
    user: User,
    response: Response,
) -> AuthResponse:
    settings = get_settings()

    raw_refresh, refresh_hash = create_refresh_token()

    session.add(
        RefreshToken(
            user_id=user.id,
            token_hash=refresh_hash,
            expires_at=datetime.now(UTC)
            + timedelta(days=settings.refresh_token_days),
        )
    )

    await session.commit()

    set_refresh_cookie(response, raw_refresh)

    return AuthResponse(
        access_token=create_access_token(user.id),
        user=UserResponse.model_validate(user),
    )


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register(
    payload: UserCreate,
    response: Response,
    _: None = Depends(validate_request_origin),
    session: AsyncSession = Depends(get_db_session),
) -> AuthResponse:
    existing = await session.scalar(
        select(User).where(User.email == payload.email)
    )

    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        name=payload.name.strip(),
        email=payload.email,
        password_hash=hash_password(payload.password),
    )

    session.add(user)
    await session.flush()

    return await issue_session(session, user, response)


@router.post("/login", response_model=AuthResponse)
async def login(
    payload: LoginRequest,
    response: Response,
    _: None = Depends(validate_request_origin),
    session: AsyncSession = Depends(get_db_session),
) -> AuthResponse:
    user = await session.scalar(
        select(User).where(User.email == payload.email)
    )

    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email or password is incorrect.",
        )

    return await issue_session(session, user, response)


@router.post("/refresh", response_model=AuthResponse)
async def refresh(
    request: Request,
    response: Response,
    _: None = Depends(validate_request_origin),
    session: AsyncSession = Depends(get_db_session),
) -> AuthResponse:
    settings = get_settings()

    raw_token = request.cookies.get(settings.refresh_cookie_name)

    if not raw_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh session not found.",
        )

    token = await session.scalar(
        select(RefreshToken)
        .where(RefreshToken.token_hash == hash_token(raw_token))
        .with_for_update()
    )

    now = datetime.now(UTC)

    if (
        not token
        or token.revoked_at
        or _as_utc(token.expires_at) <= now
    ):
        clear_refresh_cookie(response)

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh session is invalid or expired.",
        )

    token.revoked_at = now

    user = await session.get(User, token.user_id)

    if not user:
        clear_refresh_cookie(response)

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account not found.",
        )

    return await issue_session(session, user, response)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    request: Request,
    response: Response,
    _: None = Depends(validate_request_origin),
    session: AsyncSession = Depends(get_db_session),
) -> Response:
    settings = get_settings()

    raw_token = request.cookies.get(settings.refresh_cookie_name)

    if raw_token:
        token = await session.scalar(
            select(RefreshToken).where(
                RefreshToken.token_hash == hash_token(raw_token)
            )
        )

        if token and not token.revoked_at:
            token.revoked_at = datetime.now(UTC)
            await session.commit()

    clear_refresh_cookie(response)

    response.status_code = status.HTTP_204_NO_CONTENT

    return response


@router.get("/me", response_model=UserResponse)
async def me(
    user: User = Depends(get_current_user),
) -> UserResponse:
    return UserResponse.model_validate(user)
