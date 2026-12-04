from collections.abc import Sequence
from typing import List

from sqlalchemy import select, exists
from sqlalchemy.ext.asyncio import AsyncSession

from models.user import User, TelegramUser, GitHubUser


class UserRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_id(self, user_id: int) -> User | None:
        return await self.session.get(User, user_id)

    async def get_by_telegram_id(self, telegram_id: str) -> User | None:
        result = await self.session.execute(
            select(TelegramUser).join(User).where(TelegramUser.telegram_id == telegram_id)
        )
        row = result.first()
        return row[1] if row else None

    async def get_by_github_id(self, github_id: int) -> User | None:
        result = await self.session.execute(
            select(GitHubUser).join(User).where(GitHubUser.github_id == str(github_id))
        )
        row = result.first()
        return row[1] if row else None

    async def get_system_user_by_full_name(self, full_name: str) -> User | None:
        result = await self.session.execute(
            select(User).where(
                User.full_name == full_name,
                User.is_system,
            )
        )
        return result.scalars().first()

    async def list_by_ids(self, user_ids: List[int]) -> Sequence[User]:
        result = await self.session.execute(select(User).where(User.id.in_(user_ids)))
        return result.scalars().all()

    async def list_system_users(self) -> Sequence[User]:
        result = await self.session.execute(select(User).where(User.is_system))
        return result.scalars().all()

    async def create_system_user(self, full_name: str) -> User:
        result = User(
            full_name=full_name,
            is_system=True,
        )
        self.session.add(result)
        return result

    async def create_from_telegram(
        self,
        full_name: str,
        telegram_id: str,
        telegram_username: str,
    ) -> User:
        free_username = await self._lookup_free_username(telegram_username)
        result = User(
            username=free_username,
            full_name=full_name,
        )
        self.session.add(result)
        await self.session.flush()
        tg_user = TelegramUser(
            user_id=result.id,
            full_name=full_name,
            telegram_id=telegram_id,
            telegram_username=telegram_username,
        )
        self.session.add(tg_user)
        return result

    async def create_from_github(
        self,
        full_name: str,
        github_id: int,
        github_username: str,
    ) -> User:
        free_username = await self._lookup_free_username(github_username)
        result = User(
            username=free_username,
            full_name=full_name,
        )
        self.session.add(result)
        await self.session.flush()
        gh_user = GitHubUser(
            user_id=result.id,
            full_name=full_name,
            github_id=str(github_id),
            github_username=github_username,
        )
        self.session.add(gh_user)
        return result

    async def _lookup_free_username(self, base_username: str):
        candidate = base_username
        counter = 1
        while True:
            found = await self.session.scalar(select(exists().where(User.username == candidate)))
            if not found:
                return candidate
            candidate = f"{base_username}{counter}"
            counter += 1
