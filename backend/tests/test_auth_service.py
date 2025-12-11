"""Auth Service 單元測試"""

import os
from unittest.mock import AsyncMock, patch

import pytest
import httpx

from services.auth_service import AuthService


class TestAuthService:
    """測試 Auth Service"""

    def setup_method(self):
        """每個測試前的設定"""
        os.environ["DISCORD_CLIENT_ID"] = "test_client_id"
        os.environ["DISCORD_CLIENT_SECRET"] = "test_client_secret"
        os.environ["DISCORD_REDIRECT_URI"] = "http://localhost:5173/auth/callback"
        # 重新載入 AuthService 以套用新的環境變數
        AuthService.CLIENT_ID = "test_client_id"
        AuthService.CLIENT_SECRET = "test_client_secret"
        AuthService.REDIRECT_URI = "http://localhost:5173/auth/callback"

    def test_get_authorization_url(self):
        """測試產生 Discord OAuth2 授權 URL"""
        url = AuthService.get_authorization_url()

        # 驗證 URL 格式
        assert url.startswith("https://discord.com/oauth2/authorize?")
        assert "client_id=test_client_id" in url
        assert (
            "redirect_uri=http%3A%2F%2Flocalhost%3A5173%2Fauth%2Fcallback" in url
        )  # URL encoded
        assert "response_type=code" in url
        assert "scope=identify+email" in url

    @pytest.mark.asyncio
    async def test_exchange_code_success(self):
        """測試成功交換 authorization code"""
        code = "test_authorization_code"
        mock_access_token = "mock_access_token_12345"

        # Mock httpx.AsyncClient.post
        with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
            mock_response = AsyncMock()
            # json() 應該是同步方法
            mock_response.json = lambda: {"access_token": mock_access_token}
            # raise_for_status() 也應該是同步方法
            mock_response.raise_for_status = lambda: None
            mock_post.return_value = mock_response

            access_token = await AuthService.exchange_code(code)

            assert access_token == mock_access_token

            # 驗證呼叫參數
            mock_post.assert_called_once()
            call_args = mock_post.call_args
            assert call_args.args[0] == AuthService.DISCORD_OAUTH_TOKEN
            assert call_args.kwargs["data"]["code"] == code
            assert call_args.kwargs["data"]["client_id"] == "test_client_id"
            assert call_args.kwargs["data"]["client_secret"] == "test_client_secret"

    @pytest.mark.asyncio
    async def test_exchange_code_http_error(self):
        """測試 Discord API 返回 HTTP 錯誤"""
        code = "invalid_code"

        with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
            mock_response = AsyncMock()

            def raise_http_error():
                raise httpx.HTTPStatusError(
                    "Bad Request", request=AsyncMock(), response=AsyncMock()
                )

            mock_response.raise_for_status = raise_http_error
            mock_post.return_value = mock_response

            with pytest.raises(httpx.HTTPStatusError):
                await AuthService.exchange_code(code)

    @pytest.mark.asyncio
    async def test_exchange_code_missing_access_token(self):
        """測試 Discord API 回應缺少 access_token"""
        code = "test_code"

        with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
            mock_response = AsyncMock()
            # 缺少 access_token
            mock_response.json = lambda: {"token_type": "Bearer"}
            mock_response.raise_for_status = lambda: None
            mock_post.return_value = mock_response

            with pytest.raises(ValueError, match="missing access_token"):
                await AuthService.exchange_code(code)

    @pytest.mark.asyncio
    async def test_get_discord_user_success(self):
        """測試成功取得 Discord 使用者資訊"""
        access_token = "test_access_token"
        mock_user_data = {
            "id": "123456789012345678",
            "username": "testuser",
            "discriminator": "1234",
            "avatar": "abc123def456",
            "email": "test@example.com",
        }

        with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
            mock_response = AsyncMock()
            mock_response.json = lambda: mock_user_data
            mock_response.raise_for_status = lambda: None
            mock_get.return_value = mock_response

            user_info = await AuthService.get_discord_user(access_token)

            assert user_info["id"] == "123456789012345678"
            assert user_info["username"] == "testuser"
            assert user_info["discriminator"] == "1234"
            assert user_info["avatar"] == "abc123def456"
            assert user_info["email"] == "test@example.com"

            # 驗證呼叫參數
            mock_get.assert_called_once()
            call_args = mock_get.call_args
            assert call_args.args[0] == f"{AuthService.DISCORD_API_BASE}/users/@me"
            expected_auth = f"Bearer {access_token}"
            assert call_args.kwargs["headers"]["Authorization"] == expected_auth

    @pytest.mark.asyncio
    async def test_get_discord_user_http_error(self):
        """測試取得使用者資訊時 HTTP 錯誤"""
        access_token = "invalid_token"

        with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
            mock_response = AsyncMock()

            def raise_http_error():
                raise httpx.HTTPStatusError(
                    "Unauthorized", request=AsyncMock(), response=AsyncMock()
                )

            mock_response.raise_for_status = raise_http_error
            mock_get.return_value = mock_response

            with pytest.raises(httpx.HTTPStatusError):
                await AuthService.get_discord_user(access_token)

    @pytest.mark.asyncio
    async def test_get_discord_user_with_optional_fields(self):
        """測試使用者資訊中可選欄位為 None"""
        access_token = "test_access_token"
        mock_user_data = {
            "id": "123456789012345678",
            "username": "testuser",
            # email 和 avatar 可能為空
        }

        with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
            mock_response = AsyncMock()
            mock_response.json = lambda: mock_user_data
            mock_response.raise_for_status = lambda: None
            mock_get.return_value = mock_response

            user_info = await AuthService.get_discord_user(access_token)

            assert user_info["id"] == "123456789012345678"
            assert user_info["username"] == "testuser"
            assert user_info["discriminator"] == "0"  # 預設值
            assert user_info["avatar"] is None
            assert user_info["email"] is None
