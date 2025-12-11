from fastapi import APIRouter, Depends, HTTPException, Request, Header
from typing import List, Optional
from pydantic import BaseModel

from models.user import User
from .auth import get_current_user
from services.discord_service import DiscordService


router = APIRouter()


class BotGuildResponse(BaseModel):
    """Bot Guild 回應模型"""

    id: str
    name: str
    icon: Optional[str]
    member_count: int


@router.get("/guilds", response_model=List[BotGuildResponse])
async def get_bot_guilds(
    request: Request,
    current_user: User = Depends(get_current_user),  # noqa: B008
):
    """
    取得 Bot 所加入的伺服器列表

    需要登入才能存取。回傳 Bot 目前加入的所有 Discord 伺服器。
    這個端點用於前端過濾只顯示 Bot 已加入的伺服器,避免使用者選擇
    Bot 未加入的伺服器造成後續操作失敗。

    Args:
        request: FastAPI Request 物件
        current_user: 當前登入使用者 (透過 JWT 認證)

    Returns:
        List[BotGuildResponse]: Bot 加入的伺服器列表

    Raises:
        HTTPException 401: 未認證
        HTTPException 503: Bot 服務不可用
    """

    bot = getattr(request.app.state, "bot", None)

    if not bot:
        raise HTTPException(
            status_code=503,
            detail="Bot service is not available.",
        )

    try:
        guilds = DiscordService.get_bot_guilds(bot)
        return guilds
    except ValueError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e
