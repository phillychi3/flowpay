"""JWT Service 單元測試"""

import os
import time
from datetime import timedelta

import pytest
import jwt

from services.jwt_service import JWTService


class TestJWTService:
    """測試 JWT Service"""

    def setup_method(self):
        """每個測試前的設定"""
        # 使用測試用的 SECRET_KEY
        self.original_secret = os.getenv("JWT_SECRET")
        os.environ["JWT_SECRET"] = "test_secret_key_for_unit_tests"
        # 重新載入 JWTService 以套用新的環境變數
        JWTService.SECRET_KEY = "test_secret_key_for_unit_tests"

    def teardown_method(self):
        """每個測試後的清理"""
        if self.original_secret:
            os.environ["JWT_SECRET"] = self.original_secret
        else:
            os.environ.pop("JWT_SECRET", None)

    def test_create_access_token_success(self):
        """測試成功生成 JWT Token"""
        user_id = "user_id_123"
        discord_id = "123456789012345678"
        username = "testuser#1234"

        token = JWTService.create_access_token(user_id, discord_id, username)

        # 驗證 token 不為空
        assert token
        assert isinstance(token, str)

        # 驗證可以解碼
        payload = jwt.decode(
            token, JWTService.SECRET_KEY, algorithms=[JWTService.ALGORITHM]
        )
        assert payload["user_id"] == user_id
        assert payload["discord_id"] == discord_id
        assert payload["username"] == username
        assert "exp" in payload
        assert "iat" in payload

    def test_create_access_token_with_custom_expiry(self):
        """測試使用自訂過期時間生成 Token"""
        user_id = "user_id_456"
        discord_id = "987654321098765432"
        username = "customuser#5678"
        custom_expiry = timedelta(hours=1)

        token = JWTService.create_access_token(
            user_id, discord_id, username, expires_delta=custom_expiry
        )

        payload = jwt.decode(
            token, JWTService.SECRET_KEY, algorithms=[JWTService.ALGORITHM]
        )

        # 驗證過期時間約為 1 小時後 (允許 10 秒誤差)
        exp_time = payload["exp"]
        iat_time = payload["iat"]
        assert exp_time - iat_time == 3600  # 1 hour in seconds

    def test_verify_token_success(self):
        """測試成功驗證有效 Token"""
        user_id = "user_id_789"
        discord_id = "111222333444555666"
        username = "verifyuser#9999"

        token = JWTService.create_access_token(user_id, discord_id, username)
        payload = JWTService.verify_token(token)

        assert payload["user_id"] == user_id
        assert payload["discord_id"] == discord_id
        assert payload["username"] == username

    def test_verify_token_expired(self):
        """測試驗證過期的 Token"""
        user_id = "user_id_expired"
        discord_id = "777888999000111222"
        username = "expireduser#0000"

        # 生成過期時間為 -1 秒的 token (已過期)
        token = JWTService.create_access_token(
            user_id, discord_id, username, expires_delta=timedelta(seconds=-1)
        )

        # 等待確保 token 過期
        time.sleep(0.1)

        with pytest.raises(ValueError, match="Token expired"):
            JWTService.verify_token(token)

    def test_verify_token_invalid_signature(self):
        """測試驗證簽名錯誤的 Token"""
        user_id = "user_id_invalid"
        discord_id = "333444555666777888"
        username = "invaliduser#1111"

        # 使用錯誤的 secret 生成 token
        token = jwt.encode(
            {"user_id": user_id, "discord_id": discord_id, "username": username},
            "wrong_secret_key",
            algorithm="HS256",
        )

        with pytest.raises(ValueError, match="Invalid token"):
            JWTService.verify_token(token)

    def test_verify_token_malformed(self):
        """測試驗證格式錯誤的 Token"""
        malformed_token = "this.is.not.a.valid.jwt.token"

        with pytest.raises(ValueError, match="Invalid token"):
            JWTService.verify_token(malformed_token)

    def test_verify_token_missing_fields(self):
        """測試驗證缺少必要欄位的 Token"""
        # 生成缺少 username 欄位的 token
        token = jwt.encode(
            {"user_id": "test_user", "discord_id": "123456"},
            JWTService.SECRET_KEY,
            algorithm="HS256",
        )

        with pytest.raises(ValueError, match="missing required field"):
            JWTService.verify_token(token)

    def test_verify_token_empty_string(self):
        """測試驗證空字串 Token"""
        with pytest.raises(ValueError):
            JWTService.verify_token("")
