import os
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict

import jwt
from jwt.exceptions import PyJWTError


class JWTService:
    """JWT Token 管理服務"""

    # 從環境變數讀取配置
    SECRET_KEY = os.getenv("JWT_SECRET", "your_super_secret_jwt_key_here_change_this")
    ALGORITHM = "HS256"
    # JWT_EXPIRATION 單位是秒,預設 24 小時
    EXPIRE_SECONDS = int(os.getenv("JWT_EXPIRATION", "86400"))

    @classmethod
    def create_access_token(
        cls,
        user_id: str,
        discord_id: str,
        username: str,
        discord_access_token: Optional[str] = None,
        expires_delta: Optional[timedelta] = None,
    ) -> str:
        """
        生成 JWT Access Token

        Args:
            user_id: MongoDB 使用者 ID
            discord_id: Discord 使用者 ID
            username: Discord 使用者名稱
            discord_access_token: Discord OAuth2 access token (用於呼叫 Discord API)
            expires_delta: 自訂過期時間,若為 None 則使用預設值

        Returns:
            JWT Token 字串
        """
        if expires_delta is None:
            expires_delta = timedelta(seconds=cls.EXPIRE_SECONDS)

        # 設定過期時間
        expire = datetime.now(timezone.utc) + expires_delta
        iat = datetime.now(timezone.utc)

        # 建立 JWT payload
        payload = {
            "user_id": user_id,
            "discord_id": discord_id,
            "username": username,
            "exp": expire,
            "iat": iat,
        }

        # 如果提供了 Discord access token,加入 payload
        if discord_access_token:
            payload["discord_access_token"] = discord_access_token

        # 編碼生成 token
        encoded_jwt = jwt.encode(payload, cls.SECRET_KEY, algorithm=cls.ALGORITHM)
        return encoded_jwt

    @classmethod
    def verify_token(cls, token: str) -> Dict[str, str]:
        """
        驗證並解析 JWT Token

        Args:
            token: JWT Token 字串

        Returns:
            Token payload (包含 user_id, discord_id, username)

        Raises:
            ValueError: Token 無效、過期或格式錯誤
        """
        try:
            # 解碼並驗證 token
            payload = jwt.decode(token, cls.SECRET_KEY, algorithms=[cls.ALGORITHM])

            # 檢查必要欄位
            required_fields = ["user_id", "discord_id", "username"]
            for field in required_fields:
                if field not in payload:
                    raise ValueError(f"Token payload missing required field: {field}")

            return payload

        except jwt.ExpiredSignatureError as e:
            raise ValueError("Token expired") from e
        except jwt.InvalidTokenError as e:
            raise ValueError(f"Invalid token: {str(e)}") from e
        except PyJWTError as e:
            raise ValueError(f"Token validation failed: {str(e)}") from e
