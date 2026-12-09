import unittest
from unittest.mock import AsyncMock, MagicMock, Mock, patch

import httpx

from services.auth import AuthService
from models.user import User


class GitHubAuthServiceTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.service = AuthService(AsyncMock())
        self.service.users.get_by_github_id = AsyncMock()

    @staticmethod
    def make_client(token_response, user_response=None):
        client = MagicMock()
        client.__aenter__ = AsyncMock(return_value=client)
        client.__aexit__ = AsyncMock(return_value=None)
        client.post = AsyncMock(return_value=token_response)
        client.get = AsyncMock(return_value=user_response)
        return client

    async def test_github_code_exchanges_token_and_fetches_profile(self):
        token_response = Mock(content=b"access_token=gh-token&scope=user%3Aemail")
        token_response.raise_for_status = Mock()
        profile = {"id": 123, "name": "GitHub User", "login": "gh-user"}
        user_response = Mock()
        user_response.raise_for_status = Mock()
        user_response.json.return_value = profile
        client = self.make_client(token_response, user_response)
        existing_user = User(id=7, full_name="GitHub User")
        self.service.users.get_by_github_id.return_value = existing_user

        with patch(
            "services.auth.httpx.AsyncClient", return_value=client
        ), patch(
            "core.utils.settings.web_root_url", "https://web.example.com"
        ), patch(
            "core.utils.settings.github_app_client_id", "github-client-id"
        ), patch(
            "core.utils.settings.github_app_client_secret", "github-client-secret"
        ):
            result = await self.service.get_user_by_github_code("auth-code")

        self.assertEqual((existing_user, profile), result)
        client.post.assert_awaited_once_with(
            "https://github.com/login/oauth/access_token",
            data={
                "client_id": "github-client-id",
                "client_secret": "github-client-secret",
                "code": "auth-code",
                "redirect_uri": (
                    "https://web.example.com/api/v1/auth/login_via_github"
                ),
            },
        )
        client.get.assert_awaited_once_with(
            "https://api.github.com/user",
            headers={
                "Authorization": "Bearer gh-token",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2026-03-10",
            },
        )
        self.service.users.get_by_github_id.assert_awaited_once_with(123)

    async def test_github_token_error_returns_no_user(self):
        token_response = Mock(content=b"error=bad_verification_code")
        token_response.raise_for_status = Mock()
        client = self.make_client(token_response)

        with patch("services.auth.httpx.AsyncClient", return_value=client):
            result = await self.service.get_user_by_github_code("bad-code")

        self.assertEqual((None, None), result)
        client.get.assert_not_awaited()
        self.service.users.get_by_github_id.assert_not_awaited()

    async def test_github_token_missing_from_response_returns_no_user(self):
        token_response = Mock(content=b"scope=user%3Aemail&token_type=bearer")
        token_response.raise_for_status = Mock()
        client = self.make_client(token_response)

        with patch("services.auth.httpx.AsyncClient", return_value=client):
            result = await self.service.get_user_by_github_code("auth-code")

        self.assertEqual((None, None), result)
        client.get.assert_not_awaited()
        self.service.users.get_by_github_id.assert_not_awaited()

    async def test_github_http_failure_is_propagated(self):
        request = httpx.Request(
            "POST", "https://github.com/login/oauth/access_token"
        )
        response = httpx.Response(401, request=request)
        token_response = Mock(
            raise_for_status=Mock(
                side_effect=httpx.HTTPStatusError(
                    "Unauthorized", request=request, response=response
                )
            )
        )
        client = self.make_client(token_response)

        with patch("services.auth.httpx.AsyncClient", return_value=client):
            with self.assertRaises(httpx.HTTPStatusError):
                await self.service.get_user_by_github_code("auth-code")

        client.get.assert_not_awaited()


class AuthServiceRegistrationTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.session = AsyncMock()
        self.service = AuthService(self.session)
        self.service._lookup_country_code = Mock(return_value="CA")

    async def test_registers_telegram_user_and_persists_country(self):
        user = User(id=1, full_name="Telegram User")
        credentials = {
            "id": "123",
            "name": "Telegram User",
            "preferred_username": "tg-user",
        }
        self.service.users.create_from_telegram = AsyncMock(return_value=user)

        result = await self.service.register_new_user_via_telegram(
            credentials, "192.0.2.10"
        )

        self.assertIs(user, result)
        self.assertEqual("CA", user.country_code)
        self.service._lookup_country_code.assert_called_once_with("192.0.2.10")
        self.service.users.create_from_telegram.assert_awaited_once_with(
            "Telegram User", "123", "tg-user"
        )
        self.session.commit.assert_awaited_once()
        self.session.refresh.assert_awaited_once_with(user)

    async def test_registers_github_user_and_persists_country(self):
        user = User(id=2, full_name="GitHub User")
        profile = {"id": 456, "name": "GitHub User", "login": "gh-user"}
        self.service.users.create_from_github = AsyncMock(return_value=user)

        result = await self.service.register_new_user_via_github(
            profile, "198.51.100.9"
        )

        self.assertIs(user, result)
        self.assertEqual("CA", user.country_code)
        self.service._lookup_country_code.assert_called_once_with("198.51.100.9")
        self.service.users.create_from_github.assert_awaited_once_with(
            "GitHub User", 456, "gh-user"
        )
        self.session.commit.assert_awaited_once()
        self.session.refresh.assert_awaited_once_with(user)