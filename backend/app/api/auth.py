"""Authentication endpoints."""

from fastapi import APIRouter, HTTPException, status

from app.api.deps import AuthServiceDep, CurrentUserDep
from app.api.tags import ApiTag
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserRead
from app.schemas.errors import ErrorCode, ErrorResponse
from app.services.auth_service import AuthServiceError

router = APIRouter(prefix="/auth", tags=[ApiTag.AUTH])

_CONFLICT = {status.HTTP_409_CONFLICT: {"model": ErrorResponse}}
_UNAUTHORIZED = {status.HTTP_401_UNAUTHORIZED: {"model": ErrorResponse}}


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create an account",
    responses=_CONFLICT,
)
async def register(payload: RegisterRequest, service: AuthServiceDep) -> TokenResponse:
    try:
        user = await service.register(
            email=payload.email,
            password=payload.password,
            timezone=payload.timezone,
        )
    except AuthServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"detail": exc.message, "code": exc.code.value},
        ) from exc
    token = service.create_access_token(user.id)
    return TokenResponse(access_token=token)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Sign in",
    responses=_UNAUTHORIZED,
)
async def login(payload: LoginRequest, service: AuthServiceDep) -> TokenResponse:
    try:
        user = await service.authenticate(email=payload.email, password=payload.password)
    except AuthServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"detail": exc.message, "code": exc.code.value},
        ) from exc
    token = service.create_access_token(user.id)
    return TokenResponse(access_token=token)


@router.get("/me", response_model=UserRead, summary="Current user profile")
async def me(current_user: CurrentUserDep) -> UserRead:
    return UserRead.model_validate(current_user)
