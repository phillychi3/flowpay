import os
from typing import Dict, Optional
from urllib.parse import urlencode

import httpx


class AuthService:
    """Discord OAuth2 認證服務"""

    # Discord API 端點
    DISCORD_API_BASE = "https://discord.com/api/v10"
    DISCORD_OAUTH_AUTHORIZE = "https://discord.com/oauth2/authorize"
    DISCORD_OAUTH_TOKEN = "https://discord.com/api/oauth2/token"

    # 從環境變數讀取配置
    CLIENT_ID = os.getenv("DISCORD_CLIENT_ID")
    CLIENT_SECRET = os.getenv("DISCORD_CLIENT_SECRET")
    REDIRECT_URI = os.getenv("DISCORD_REDIRECT_URI")

    @classmethod
    def get_authorization_url(cls) -> str:
        """
        產生 Discord OAuth2 授權 URL

        Returns:
            Discord OAuth2 授權 URL
        """
        params = {
            "client_id": cls.CLIENT_ID,
            "redirect_uri": cls.REDIRECT_URI,
            "response_type": "code",
            "scope": "identify email guilds",  # 加入 guilds scope 以存取伺服器列表
        }
        return f"{cls.DISCORD_OAUTH_AUTHORIZE}?{urlencode(params)}"

    @classmethod
    async def exchange_code(cls, code: str) -> str:
        """
        使用 authorization code 交換 access token

        Args:
            code: Discord OAuth2 authorization code

        Returns:
            Discord access token

        Raises:
            httpx.HTTPStatusError: Discord API 返回錯誤
            ValueError: 回應格式錯誤或缺少 access_token
        """
        data = {
            "client_id": cls.CLIENT_ID,
            "client_secret": cls.CLIENT_SECRET,
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": cls.REDIRECT_URI,
        }

        headers = {"Content-Type": "application/x-www-form-urlencoded"}

        async with httpx.AsyncClient() as client:
            response = await client.post(
                cls.DISCORD_OAUTH_TOKEN, data=data, headers=headers
            )
            response.raise_for_status()

            token_data = response.json()

            if "access_token" not in token_data:
                raise ValueError("Discord API response missing access_token")

            return token_data["access_token"]

    @classmethod
    async def get_discord_user(cls, access_token: str) -> Dict[str, Optional[str]]:
        """
        使用 access token 取得 Discord 使用者資訊

        Args:
            access_token: Discord access token

        Returns:
            使用者資訊 dict (包含 id, username, avatar, email)

        Raises:
            httpx.HTTPStatusError: Discord API 返回錯誤
        """
        headers = {"Authorization": f"Bearer {access_token}"}

        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{cls.DISCORD_API_BASE}/users/@me", headers=headers
            )
            response.raise_for_status()

            user_data = response.json()

            # 提取需要的欄位
            return {
                "id": user_data.get("id"),
                "username": user_data.get("username"),
                "discriminator": user_data.get("discriminator", "0"),
                "avatar": user_data.get("avatar"),
                "email": user_data.get("email"),
            }
