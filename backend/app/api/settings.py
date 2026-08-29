"""User notification and digest settings."""

from fastapi import APIRouter

from app.api.deps import CurrentUserDep, UserSettingsServiceDep
from app.api.tags import ApiTag
from app.schemas.user_settings import UserSettingsRead, UserSettingsUpdate

router = APIRouter(prefix="/settings", tags=[ApiTag.SETTINGS])


@router.get("", response_model=UserSettingsRead, summary="Get notification settings")
async def get_settings(
    service: UserSettingsServiceDep,
    current_user: CurrentUserDep,
) -> UserSettingsRead:
    settings = await service.get_or_create(current_user.id)
    return UserSettingsRead.from_model(settings)


@router.patch("", response_model=UserSettingsRead, summary="Update notification settings")
async def update_settings(
    payload: UserSettingsUpdate,
    service: UserSettingsServiceDep,
    current_user: CurrentUserDep,
) -> UserSettingsRead:
    settings = await service.update(current_user.id, payload)
    return UserSettingsRead.from_model(settings)
