from typing import List, Optional
from fastapi import APIRouter, HTTPException, status, Depends, Header
from bson import ObjectId, errors as bson_errors
from pydantic import BaseModel

from models import UserResponse
from models.user import User
from services.user_service import UserService
from services.discord_service import DiscordService
from api.auth import get_current_user

router = APIRouter(prefix="/users", tags=["users"])


class UserCreateRequest(BaseModel):
    """建立/更新使用者請求"""

    discord_id: str
    username: str
    discriminator: str = "0"
    avatar: Optional[str] = None
    email: Optional[str] = None


class BatchUserRequest(BaseModel):
    user_ids: List[str]


@router.get("/me", response_model=UserResponse)
async def get_current_user_endpoint(current_user: User = Depends(get_current_user)):
    """取得當前使用者資訊 (需要 JWT 認證)"""
    return UserResponse.model_validate(current_user)


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(user_id: str):
    """根據 MongoDB ID 取得使用者"""
    try:
        ObjectId(user_id)
    except (bson_errors.InvalidId, TypeError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="無效的使用者 ID 格式"
        )

    user = await UserService.get_user_by_id(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="找不到指定的使用者"
        )

    return user


@router.get("/discord/{discord_id}", response_model=UserResponse)
async def get_user_by_discord_id(discord_id: str):
    """根據 Discord ID 查詢使用者"""
    user = await UserService.get_user_by_discord_id(discord_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="找不到指定 Discord ID 的使用者",
        )

    return user


@router.get("/", response_model=List[UserResponse])
async def list_users(skip: int = 0, limit: int = 50):
    """列出所有使用者（支援分頁）"""
    try:
        users = await UserService.list_users(skip=skip, limit=limit)
        return users
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"查詢使用者失敗: {str(e)}",
        )


@router.post("/", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_or_update_user(user_data: UserCreateRequest):
    """建立或更新使用者（用於 Discord OAuth）"""
    try:
        user = await UserService.create_or_update_user(
            discord_id=user_data.discord_id,
            username=user_data.username,
            discriminator=user_data.discriminator,
            avatar=user_data.avatar,
            email=user_data.email,
        )
        return user
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"建立/更新使用者失敗: {str(e)}",
        )


@router.post("/batch", response_model=List[UserResponse])
async def get_users_batch(request: BatchUserRequest):
    """批次取得多個使用者"""
    try:
        users = await UserService.get_users_by_ids(request.user_ids)
        return users
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"批次查詢使用者失敗: {str(e)}",
        )


class GuildResponse(BaseModel):
    """Guild 回應模型"""

    id: str
    name: str
    icon: Optional[str] = None
    owner: bool = False
    permissions: Optional[str] = None
    icon_url: Optional[str] = None


class GuildMemberResponse(BaseModel):
    """Guild 成員回應模型"""

    discord_id: str
    username: str
    avatar: Optional[str] = None
    avatar_url: Optional[str] = None
    bot: bool = False


@router.get("/me/guilds", response_model=List[GuildResponse])
async def get_current_user_guilds(
    current_user: User = Depends(get_current_user),
    authorization: str = Header(None),
):
    """
    取得當前使用者的 Discord Guilds (伺服器列表)

    需要有效的 JWT Token。使用 Token 中的 discord_access_token 呼叫 Discord API。

    Returns:
        List[GuildResponse]: 使用者所屬的 Discord Guilds 列表

    Raises:
        HTTPException 401: 未認證或 Token 無效
        HTTPException 500: Discord API 呼叫失敗
    """
    try:
        if not authorization or not authorization.startswith("Bearer "):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Missing or invalid token",
            )

        token = authorization.split(" ")[1]

        from services.jwt_service import JWTService

        payload = JWTService.verify_token(token)

        discord_access_token = payload.get("discord_access_token")

        if not discord_access_token:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="缺少 Discord access token,請重新登入",
            )

        guilds = await DiscordService.get_user_guilds(discord_access_token)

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
async def get_guild_members_by_id(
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
