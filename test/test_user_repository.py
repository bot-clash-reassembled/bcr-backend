import unittest
from unittest.mock import AsyncMock, Mock

from models.user import GitHubUser, TelegramUser, User
from repositories.user import UserRepository


class UserRepositoryAuthTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.session = Mock()
        self.session.execute = AsyncMock()
        self.session.scalar = AsyncMock()
        self.session.add = Mock()
        self.session.flush = AsyncMock()
        self.repository = UserRepository(self.session)

    async def test_get_by_telegram_id_queries_provider_identity(self):
        user = User(id=10, full_name="Telegram User")
        result = Mock()
        result.scalar_one_or_none.return_value = user
        self.session.execute.return_value = result

        found_user = await self.repository.get_by_telegram_id("tg-123")

        self.assertIs(user, found_user)
        statement = self.session.execute.await_args.args[0]
        compiled = statement.compile()
        self.assertIn("telegram_users", str(compiled))
        self.assertIn("tg-123", compiled.params.values())

    async def test_get_by_github_id_queries_provider_identity_as_string(self):
        user = User(id=11, full_name="GitHub User")
        result = Mock()
        result.scalar_one_or_none.return_value = user
        self.session.execute.return_value = result

        found_user = await self.repository.get_by_github_id(456)

        self.assertIs(user, found_user)
        statement = self.session.execute.await_args.args[0]
        compiled = statement.compile()
        self.assertIn("github_users", str(compiled))
        self.assertIn("456", compiled.params.values())

    async def _assign_generated_user_id(self):
        added_users = [
            call.args[0]
            for call in self.session.add.call_args_list
            if isinstance(call.args[0], User)
        ]
        added_users[0].id = 42

    async def test_create_telegram_identity_avoids_username_collisions(self):
        self.session.scalar.side_effect = [True, True, False]
        self.session.flush.side_effect = self._assign_generated_user_id

        user = await self.repository.create_from_telegram(
            "Telegram User", "tg-123", "player"
        )

        added = [call.args[0] for call in self.session.add.call_args_list]
        self.assertEqual("player2", user.username)
        self.assertIsInstance(added[1], TelegramUser)
        self.assertEqual(42, added[1].user_id)
        self.assertEqual("tg-123", added[1].telegram_id)
        self.assertEqual("player", added[1].telegram_username)
        self.assertEqual(
            ["player", "player1", "player2"],
            [
                next(iter(call.args[0].compile().params.values()))
                for call in self.session.scalar.await_args_list
            ],
        )
        self.session.flush.assert_awaited_once()

    async def test_create_github_identity_avoids_username_collisions(self):
        self.session.scalar.side_effect = [True, False]
        self.session.flush.side_effect = self._assign_generated_user_id

        user = await self.repository.create_from_github(
            "GitHub User", 456, "player"
        )

        added = [call.args[0] for call in self.session.add.call_args_list]
        self.assertEqual("player1", user.username)
        self.assertIsInstance(added[1], GitHubUser)
        self.assertEqual(42, added[1].user_id)
        self.assertEqual("456", added[1].github_id)
        self.assertEqual("player", added[1].github_username)
        self.assertEqual(
            ["player", "player1"],
            [
                next(iter(call.args[0].compile().params.values()))
                for call in self.session.scalar.await_args_list
            ],
        )
        self.session.flush.assert_awaited_once()