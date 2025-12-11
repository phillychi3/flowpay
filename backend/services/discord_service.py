import os
from typing import List, Dict, Optional
import httpx


class DiscordService:
    """Discord API 服務"""

    DISCORD_API_BASE = "https://discord.com/api/v10"
    BOT_TOKEN = os.getenv("BOT_TOKEN")

    @classmethod
    async def get_user_guilds(cls, access_token: str) -> List[Dict]:
        """
        取得使用者的 Discord Guilds (伺服器列表)

        使用 OAuth2 access token 呼叫 Discord API 取得使用者所屬的 Guilds。

        Args:
            access_token: Discord OAuth2 access token

        Returns:
            List[Dict]: Guilds 列表,每個 Guild 包含:
                - id (str): Guild ID
                - name (str): Guild 名稱
                - icon (Optional[str]): Guild 圖示 hash
                - owner (bool): 使用者是否為 Guild 擁有者
                - permissions (str): 使用者在該 Guild 的權限

        Raises:
            httpx.HTTPStatusError: Discord API 返回錯誤
        """
        headers = {"Authorization": f"Bearer {access_token}"}

        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{cls.DISCORD_API_BASE}/users/@me/guilds", headers=headers
            )
            response.raise_for_status()

            guilds = response.json()

            # 回傳前端需要的欄位
            return [
                {
                    "id": guild.get("id"),
                    "name": guild.get("name"),
                    "icon": guild.get("icon"),
                    "owner": guild.get("owner", False),
                    "permissions": guild.get("permissions"),
                }
                for guild in guilds
            ]

    @classmethod
    async def get_guild_members(cls, guild_id: str) -> List[Dict]:
        """
        取得 Guild 的成員列表

        使用 Bot Token 呼叫 Discord API 取得指定 Guild 的成員列表。
        注意: 需要 Bot 已加入該 Guild 且有 GUILD_MEMBERS intent。

        Args:
            guild_id: Discord Guild ID

        Returns:
            List[Dict]: 成員列表,每個成員包含:
                - discord_id (str): 成員的 Discord ID
                - username (str): 使用者名稱
                - avatar (Optional[str]): 頭像 hash
                - bot (bool): 是否為 Bot

        Raises:
            httpx.HTTPStatusError: Discord API 返回錯誤 (例如 Bot 未加入 Guild)
            ValueError: 缺少 BOT_TOKEN 環境變數
        """
        if not cls.BOT_TOKEN:
            raise ValueError("缺少 BOT_TOKEN 環境變數")

        headers = {"Authorization": f"Bot {cls.BOT_TOKEN}"}

        async with httpx.AsyncClient() as client:
            # Discord API 限制每次最多回傳 1000 個成員
            # 如果需要分頁,可以使用 ?limit=1000&after=<user_id>
            response = await client.get(
                f"{cls.DISCORD_API_BASE}/guilds/{guild_id}/members",
                headers=headers,
                params={"limit": 1000},
            )
            response.raise_for_status()

            members = response.json()

            # 回傳前端需要的欄位
            return [
                {
                    "discord_id": member.get("user", {}).get("id"),
                    "username": member.get("user", {}).get("username"),
                    "avatar": member.get("user", {}).get("avatar"),
                    "bot": member.get("user", {}).get("bot", False),
                }
                for member in members
                if "user" in member
            ]

    @classmethod
    def get_avatar_url(cls, user_id: str, avatar_hash: Optional[str]) -> Optional[str]:
        """
        產生 Discord 頭像 URL

        Args:
            user_id: Discord 使用者 ID
            avatar_hash: 頭像 hash (從 Discord API 取得)

        Returns:
            完整的頭像 URL,如果沒有自訂頭像則回傳 None
        """
        if not avatar_hash:
            return None

        # Discord CDN URL 格式
        return f"https://cdn.discordapp.com/avatars/{user_id}/{avatar_hash}.png"

    @classmethod
    def get_guild_icon_url(
        cls, guild_id: str, icon_hash: Optional[str]
    ) -> Optional[str]:
        """
        產生 Discord Guild 圖示 URL

        Args:
            guild_id: Guild ID
            icon_hash: 圖示 hash (從 Discord API 取得)

        Returns:
            完整的圖示 URL,如果沒有自訂圖示則回傳 None
        """
        if not icon_hash:
            return None

        # Discord CDN URL 格式
        return f"https://cdn.discordapp.com/icons/{guild_id}/{icon_hash}.png"

    @classmethod
    def get_bot_guilds(cls, bot) -> List[Dict]:
        """
        取得 Bot 所加入的 Discord Guilds

        從 Discord Bot 實例取得 Bot 目前加入的所有伺服器列表。
        這是記憶體操作,無需呼叫 Discord API。

        Args:
            bot: Discord Bot 實例 (discord.Client 或 discord.ext.commands.Bot)

        Returns:
            List[Dict]: Guilds 列表,每個 Guild 包含:
                - id (str): Guild ID
                - name (str): Guild 名稱
                - icon (Optional[str]): Guild 圖示 hash
                - member_count (int): 成員數量

        Raises:
            ValueError: Bot 未提供或未就緒
        """
        if not bot:
            raise ValueError("Bot instance is required")

        if not bot.is_ready():
            raise ValueError("Bot is not ready")

        return [
            {
                "id": str(guild.id),
                "name": guild.name,
                "icon": guild.icon.key if guild.icon else None,
                "member_count": guild.member_count,
            }
            for guild in bot.guilds
        ]
