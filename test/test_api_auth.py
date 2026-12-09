import unittest
from unittest.mock import AsyncMock, patch

import jwt
from fastapi.testclient import TestClient

from models.user import User
from entrypoints.web_api import app


class AuthTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    @patch("services.auth.BcrPyJWKClient")
    @patch("jwt.decode")
    @patch("repositories.user.UserRepository.get_by_telegram_id")
    def test_login_existing_user_success(
        self, mock_repo_get_by_telegram_id, mock_decode, mock_jwk_client
    ):
        # Arrange
        mock_jwk_client.return_value.get_signing_key_from_jwt.return_value.key = (
            "fake_key"
        )
        mock_decode.return_value = {
            "id": "123",
            "name": "Foo",
            "preferred_username": "bar",
            "iss": "https://oauth.telegram.org",
            "aud": "8829704061",
        }
        mock_repo_get_by_telegram_id.return_value = User(
            id=1, full_name="Foo", telegram_id="123", telegram_username="bar"
        )
        payload = {
            "id_token": "fake_token",
        }

        # Act
        response = self.client.post("/api/v1/auth/login_via_telegram", json=payload)

        # Assert
        self.assertEqual(200, response.status_code)
        self.assertEqual(1, response.json()["id"])
        self.assertEqual("bar", response.json()["telegram_username"])

    @patch("services.auth.BcrPyJWKClient")
    @patch("jwt.decode")
    def test_login_invalid_token(self, mock_decode, mock_jwk_client):
        # Arrange
        mock_jwk_client.return_value.get_signing_key_from_jwt.return_value.key = (
            "fake_key"
        )
        mock_decode.side_effect = jwt.InvalidTokenError("Invalid signature")

        payload = {
            "id_token": "invalid_token",
        }

        # Act
        response = self.client.post("/api/v1/auth/login_via_telegram", json=payload)

        # Assert
        self.assertEqual(400, response.status_code)
        self.assertIn(
            "Telegram ID token is either expired or invalid", response.json()["detail"]
        )

    def test_login_via_telegram_registers_new_user(self):
        credentials = {
            "id": "123",
            "name": "Foo",
            "preferred_username": "bar",
        }
        user = User(id=2, full_name="Foo", telegram_id="123", telegram_username="bar")

        with patch(
            "services.auth.AuthService.get_user_by_telegram_id_token",
            new=AsyncMock(return_value=(None, credentials)),
        ), patch(
            "services.auth.AuthService.register_new_user_via_telegram",
            new=AsyncMock(return_value=user),
        ) as register_user, patch(
            "services.auth.AuthService.create_user_session_token",
            return_value=("session-token", 3600),
        ), patch("api.v1.auth.settings.new_registrations_allowed", True):
            response = self.client.post(
                "/api/v1/auth/login_via_telegram",
                json={"id_token": "valid-token"},
                headers={"x-forwarded-for": "192.0.2.1"},
            )

        self.assertEqual(200, response.status_code)
        self.assertEqual(2, response.json()["id"])
        register_user.assert_awaited_once_with(credentials, "192.0.2.1")
        self.assert_session_cookie(response, "session-token", 3600)

    def test_login_via_telegram_rejects_registration_when_disabled(self):
        credentials = {"id": "123", "name": "Foo", "preferred_username": "bar"}

        with patch(
            "services.auth.AuthService.get_user_by_telegram_id_token",
            new=AsyncMock(return_value=(None, credentials)),
        ), patch(
            "services.auth.AuthService.register_new_user_via_telegram",
            new=AsyncMock(),
        ) as register_user, patch(
            "services.auth.AuthService.create_user_session_token"
        ) as create_session, patch(
            "api.v1.auth.settings.new_registrations_allowed", False
        ):
            response = self.client.post(
                "/api/v1/auth/login_via_telegram",
                json={"id_token": "valid-token"},
            )

        self.assertEqual(422, response.status_code)
        self.assertEqual(
            "New user registrations are not allowed at the moment",
            response.json()["detail"],
        )
        register_user.assert_not_awaited()
        create_session.assert_not_called()
        self.assertNotIn("set-cookie", response.headers)

    def test_login_via_github_existing_user_redirects_and_sets_cookie(self):
        user = User(id=3, full_name="GitHub User")
        profile = {"id": 456, "name": "GitHub User", "login": "gh-user"}

        with patch(
            "services.auth.AuthService.get_user_by_github_code",
            new=AsyncMock(return_value=(user, profile)),
        ), patch(
            "services.auth.AuthService.create_user_session_token",
            return_value=("github-session", 1800),
        ), patch(
            "api.v1.auth.settings.web_root_url", "https://web.example.com"
        ):
            response = self.client.get(
                "/api/v1/auth/login_via_github",
                params={"code": "github-code"},
                follow_redirects=False,
            )

        self.assertEqual(302, response.status_code)
        self.assertEqual("https://web.example.com/login", response.headers["location"])
        self.assert_session_cookie(response, "github-session", 1800)

    def test_login_via_github_registers_new_user(self):
        profile = {"id": 456, "name": "GitHub User", "login": "gh-user"}
        user = User(id=4, full_name="GitHub User")

        with patch(
            "services.auth.AuthService.get_user_by_github_code",
            new=AsyncMock(return_value=(None, profile)),
        ), patch(
            "services.auth.AuthService.register_new_user_via_github",
            new=AsyncMock(return_value=user),
        ) as register_user, patch(
            "services.auth.AuthService.create_user_session_token",
            return_value=("github-session", 1800),
        ), patch("api.v1.auth.settings.new_registrations_allowed", True):
            response = self.client.get(
                "/api/v1/auth/login_via_github",
                params={"code": "github-code"},
                headers={"x-forwarded-for": "198.51.100.8"},
                follow_redirects=False,
            )

        self.assertEqual(302, response.status_code)
        register_user.assert_awaited_once_with(profile, "198.51.100.8")
        self.assert_session_cookie(response, "github-session", 1800)

    def test_login_via_github_rejects_registration_when_disabled(self):
        profile = {"id": 456, "name": "GitHub User", "login": "gh-user"}

        with patch(
            "services.auth.AuthService.get_user_by_github_code",
            new=AsyncMock(return_value=(None, profile)),
        ), patch(
            "services.auth.AuthService.register_new_user_via_github",
            new=AsyncMock(),
        ) as register_user, patch(
            "services.auth.AuthService.create_user_session_token"
        ) as create_session, patch(
            "api.v1.auth.settings.new_registrations_allowed", False
        ):
            response = self.client.get(
                "/api/v1/auth/login_via_github",
                params={"code": "github-code"},
                follow_redirects=False,
            )

        self.assertEqual(422, response.status_code)
        register_user.assert_not_awaited()
        create_session.assert_not_called()
        self.assertNotIn("set-cookie", response.headers)

    def test_login_via_github_invalid_code_returns_provider_error(self):
        with patch(
            "services.auth.AuthService.get_user_by_github_code",
            new=AsyncMock(return_value=(None, None)),
        ):
            response = self.client.get(
                "/api/v1/auth/login_via_github",
                params={"code": "invalid-code"},
                follow_redirects=False,
            )

        self.assertEqual(400, response.status_code)
        self.assertEqual(
            "GitHub code is either expired or invalid", response.json()["detail"]
        )

    def test_public_config_includes_github_authorization_url(self):
        with patch(
            "api.v1.config.settings.telegram_bot_id", "quux"
        ), patch(
            "api.v1.config.settings.github_app_client_id", "github-client-id"
        ), patch(
            "core.utils.settings.web_root_url", "https://web.example.com"
        ):
            response = self.client.get("/api/v1/config")

        self.assertEqual(200, response.status_code)
        self.assertEqual("quux", response.json()["telegram_bot_id"])
        self.assertEqual(
            "https://github.com/login/oauth/authorize?client_id=github-client-id"
            "&redirect_uri=https://web.example.com/api/v1/auth/login_via_github",
            response.json()["github_authorize_url"],
        )

    def assert_session_cookie(self, response, token, max_age):
        cookie = response.headers["set-cookie"]
        self.assertIn(f"bcr_session={token};", cookie)
        self.assertIn("HttpOnly", cookie)
        self.assertIn("Secure", cookie)
        self.assertIn("SameSite=lax", cookie)
        self.assertIn(f"Max-Age={max_age}", cookie)
