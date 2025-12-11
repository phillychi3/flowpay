from typing import List
from fastapi import APIRouter, HTTPException, status, Depends
from pydantic import BaseModel

from models.user import User
from services.discord_service import DiscordService
from services.jwt_service import JWTService
from api.auth import get_current_user

router = APIRouter(prefix="/discord", tags=["Discord"])


class GuildResponse(BaseModel):
    """Guild 回應模型"""

    id: str
    name: str
    icon: str | None = None
    owner: bool = False
    permissions: str | None = None
    icon_url: str | None = None


class GuildMemberResponse(BaseModel):
    """Guild 成員回應模型"""

    discord_id: str
    username: str
    avatar: str | None = None
    avatar_url: str | None = None
    bot: bool = False


@router.get("/guilds", response_model=List[GuildResponse])
async def get_user_guilds(current_user: User = Depends(get_current_user)):
    """
    取得當前使用者的 Discord Guilds (伺服器列表)

    需要有效的 JWT Token。使用 Token 中的 access_token 呼叫 Discord API。

    Returns:
        List[GuildResponse]: 使用者所屬的 Discord Guilds 列表

    Raises:
        HTTPException 401: 未認證或 Token 無效
        HTTPException 500: Discord API 呼叫失敗
    """
    try:
        # 從 JWT payload 中取得 Discord access_token
        # 注意: 這裡假設 access_token 儲存在 user 物件中
        # 如果沒有,需要從 JWT 的其他地方取得或重新設計認證流程
        access_token = getattr(current_user, "access_token", None)

        if not access_token:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="缺少 Discord access token,請重新登入",
            )

        # 呼叫 Discord API 取得 Guilds
        guilds = await DiscordService.get_user_guilds(access_token)

        # 加入 icon_url
        return [
            GuildResponse(
                id=guild["id"],
                name=guild["name"],
                icon=guild.get("icon"),
                owner=guild.get("owner", False),
                permissions=guild.get("permissions"),
                icon_url=DiscordService.get_guild_icon_url(
                    guild["id"], guild.get("icon")
                ),
            )
            for guild in guilds
        ]

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"取得 Discord Guilds 失敗: {str(e)}",
        )


@router.get("/guilds/{guild_id}/members", response_model=List[GuildMemberResponse])
async def get_guild_members(
    guild_id: str, current_user: User = Depends(get_current_user)
):
    """
    取得指定 Guild 的成員列表

    需要有效的 JWT Token。使用 Bot Token 呼叫 Discord API。
    注意: Bot 必須已加入該 Guild 且有適當的權限。

    Args:
        guild_id: Discord Guild ID

    Returns:
        List[GuildMemberResponse]: Guild 成員列表

    Raises:
        HTTPException 401: 未認證
        HTTPException 403: Bot 未加入該 Guild 或無權限
        HTTPException 500: Discord API 呼叫失敗
    """
    try:
        members = await DiscordService.get_guild_members(guild_id)

        return [
            GuildMemberResponse(
                discord_id=member["discord_id"],
                username=member["username"],
                avatar=member.get("avatar"),
                avatar_url=DiscordService.get_avatar_url(
                    member["discord_id"], member.get("avatar")
                ),
                bot=member.get("bot", False),
            )
            for member in members
        ]

    except HTTPException:
        raise
    except Exception as e:
        if "403" in str(e) or "Forbidden" in str(e):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Bot 未加入此 Discord 伺服器或無權限存取成員列表",
            )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"取得 Guild 成員失敗: {str(e)}",
        )
