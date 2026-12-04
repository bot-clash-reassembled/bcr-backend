from typing import Annotated, Protocol, Any

from fastapi import Request, HTTPException, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from core.db import get_db
from models.user import User
from services.auth import AuthService


def require_user(request: Request):
    user: User = getattr(request.state, "user", None)
    if user is None:
        raise HTTPException(status_code=401, detail="Unauthorized")
    if user.is_banned:
        raise HTTPException(status_code=403, detail="Forbidden")
    return user


async def get_auth_service(session: AsyncSession = Depends(get_db)):
    return AuthService(session)


class LoginFlow(Protocol):
    async def get_existing_user(self, raw_credentials) -> tuple[User | None, Any]:
        ...

    async def register_new_user(self, parsed_credentials, user_ip: str | None) -> User:
        ...

    async def create_user_session_token(self, user: User) -> tuple[str, int]:
        ...

    async def get_credentials_name(self) -> str:
        ...


class TelegramLoginFlow(LoginFlow):
    def __init__(self, auth_service: AuthService):
        self._auth_service = auth_service

    async def get_existing_user(self, raw_credentials) -> tuple[User | None, Any]:
        return await self._auth_service.get_user_by_telegram_id_token(raw_credentials)

    async def register_new_user(self, parsed_credentials, user_ip: str | None) -> User:
        return await self._auth_service.register_new_user_via_telegram(
            parsed_credentials, user_ip
        )

    async def create_user_session_token(self, user: User) -> tuple[str, int]:
        return self._auth_service.create_user_session_token(user)

    async def get_credentials_name(self) -> str:
        return "Telegram ID token"


async def get_tg_login_flow(auth_service: AuthService = Depends(get_auth_service)):
    return TelegramLoginFlow(auth_service)


class GitHubLoginFlow(LoginFlow):
    def __init__(self, auth_service: AuthService):
        self._auth_service = auth_service

    async def get_existing_user(self, raw_credentials) -> tuple[User | None, Any]:
        return await self._auth_service.get_user_by_github_code(raw_credentials)

    async def register_new_user(self, parsed_credentials, user_ip: str | None) -> User:
        return await self._auth_service.register_new_user_via_github(
            parsed_credentials, user_ip
        )

    async def create_user_session_token(self, user: User) -> tuple[str, int]:
        return self._auth_service.create_user_session_token(user)

    async def get_credentials_name(self) -> str:
        return "GitHub code"


async def get_github_login_flow(auth_service: AuthService = Depends(get_auth_service)):
    return GitHubLoginFlow(auth_service)


RequireUserDep = Annotated[User, Depends(require_user)]
TelegramLoginFlowDep = Annotated[TelegramLoginFlow, Depends(get_tg_login_flow)]
GitHubLoginFlowDep = Annotated[GitHubLoginFlow, Depends(get_github_login_flow)]
