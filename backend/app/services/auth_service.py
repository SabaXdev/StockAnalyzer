"""User registration, login, and JWT token handling."""

from datetime import UTC, datetime, timedelta

from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.models import User, UserSettings
from app.schemas.errors import ErrorCode

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class AuthServiceError(Exception):
    def __init__(self, code: ErrorCode, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(message)


class AuthService:
    def __init__(self, session: AsyncSession, *, settings: Settings | None = None) -> None:
        self._session = session
        self._settings = settings or get_settings()

    @staticmethod
    def hash_password(password: str) -> str:
        return pwd_context.hash(password)

    @staticmethod
    def verify_password(plain: str, hashed: str) -> bool:
        return pwd_context.verify(plain, hashed)

    def create_access_token(self, user_id: int) -> str:
        expire = datetime.now(tz=UTC) + timedelta(minutes=self._settings.jwt_expire_minutes)
        payload = {"sub": str(user_id), "exp": expire}
        return jwt.encode(
            payload,
            self._settings.jwt_secret,
            algorithm=self._settings.jwt_algorithm,
        )

    def decode_token(self, token: str) -> int:
        try:
            payload = jwt.decode(
                token,
                self._settings.jwt_secret,
                algorithms=[self._settings.jwt_algorithm],
            )
            user_id = int(payload["sub"])
        except (JWTError, KeyError, ValueError) as exc:
            raise AuthServiceError(ErrorCode.UNAUTHORIZED, "Invalid or expired token.") from exc
        return user_id

    async def register(self, *, email: str, password: str, timezone: str = "America/New_York") -> User:
        normalized_email = email.strip().lower()
        existing = await self._session.scalar(select(User).where(User.email == normalized_email))
        if existing is not None:
            raise AuthServiceError(ErrorCode.DUPLICATE_EMAIL, "Email is already registered.")

        user = User(
            email=normalized_email,
            password_hash=self.hash_password(password),
            timezone=timezone,
        )
        self._session.add(user)
        await self._session.flush()
        self._session.add(UserSettings(user_id=user.id))
        await self._session.commit()
        await self._session.refresh(user)
        return user

    async def authenticate(self, *, email: str, password: str) -> User:
        normalized_email = email.strip().lower()
        user = await self._session.scalar(select(User).where(User.email == normalized_email))
        if user is None or not self.verify_password(password, user.password_hash):
            raise AuthServiceError(ErrorCode.INVALID_CREDENTIALS, "Invalid email or password.")
        return user

    async def get_user_by_id(self, user_id: int) -> User | None:
        return await self._session.get(User, user_id)
