"""Shared FastAPI dependencies."""

from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.database import get_session
from app.models import User
from app.schemas.errors import ErrorCode
from app.services.auth_service import AuthService, AuthServiceError
from app.services.collection_service import CollectionService
from app.services.digest_service import DigestService
from app.services.history_service import HistoryService
from app.services.post_service import PostService
from app.services.signal_service import SignalService
from app.services.source_service import SourceService
from app.services.anomaly_service import AnomalyService
from app.services.synthesis_service import SynthesisService
from app.services.user_settings_service import UserSettingsService
from app.services.watchlist_service import WatchlistService

SessionDep = Annotated[AsyncSession, Depends(get_session)]
SettingsDep = Annotated[Settings, Depends(get_settings)]
security = HTTPBearer(auto_error=False)


def get_auth_service(session: SessionDep, settings: SettingsDep) -> AuthService:
    return AuthService(session, settings=settings)


def get_source_service(session: SessionDep) -> SourceService:
    return SourceService(session)


def get_post_service(session: SessionDep) -> PostService:
    return PostService(session)


def get_collection_service(session: SessionDep, settings: SettingsDep) -> CollectionService:
    return CollectionService(session, settings=settings)


def get_signal_service(session: SessionDep) -> SignalService:
    return SignalService(session)


def get_watchlist_service(session: SessionDep) -> WatchlistService:
    return WatchlistService(session)


def get_user_settings_service(session: SessionDep) -> UserSettingsService:
    return UserSettingsService(session)


def get_anomaly_service(session: SessionDep, settings: SettingsDep) -> AnomalyService:
    return AnomalyService(session, settings=settings)


def get_synthesis_service(session: SessionDep, settings: SettingsDep) -> SynthesisService:
    return SynthesisService(session, settings=settings)


def get_digest_service(session: SessionDep, settings: SettingsDep) -> DigestService:
    return DigestService(session, settings=settings)


def get_history_service(session: SessionDep) -> HistoryService:
    return HistoryService(session)


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]
SourceServiceDep = Annotated[SourceService, Depends(get_source_service)]
PostServiceDep = Annotated[PostService, Depends(get_post_service)]
CollectionServiceDep = Annotated[CollectionService, Depends(get_collection_service)]
SignalServiceDep = Annotated[SignalService, Depends(get_signal_service)]
WatchlistServiceDep = Annotated[WatchlistService, Depends(get_watchlist_service)]
UserSettingsServiceDep = Annotated[UserSettingsService, Depends(get_user_settings_service)]
AnomalyServiceDep = Annotated[AnomalyService, Depends(get_anomaly_service)]
SynthesisServiceDep = Annotated[SynthesisService, Depends(get_synthesis_service)]
DigestServiceDep = Annotated[DigestService, Depends(get_digest_service)]
HistoryServiceDep = Annotated[HistoryService, Depends(get_history_service)]


async def get_current_user(
    session: SessionDep,
    settings: SettingsDep,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(security)],
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"detail": "Authentication required.", "code": ErrorCode.UNAUTHORIZED.value},
        )
    auth = AuthService(session, settings=settings)
    try:
        user_id = auth.decode_token(credentials.credentials)
    except AuthServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"detail": exc.message, "code": exc.code.value},
        ) from exc

    user = await auth.get_user_by_id(user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"detail": "User not found.", "code": ErrorCode.USER_NOT_FOUND.value},
        )
    return user


CurrentUserDep = Annotated[User, Depends(get_current_user)]
