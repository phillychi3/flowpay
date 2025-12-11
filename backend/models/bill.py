from pydantic import Field
from typing import List, Optional
from datetime import datetime
from enum import Enum
from .base import BaseDBModel, PyObjectId


class BillStatus(str, Enum):
    """帳單狀態"""

    OPEN = "open"  # 進行中
    SETTLED = "settled"  # 已結算


class Bill(BaseDBModel):
    """帳單模型"""

    model_config = {
        "json_schema_extra": {
            "example": {
                "title": "週末聚餐",
                "description": "朋友聚會吃飯",
                "creator_id": "123456789012345678",
                "participants": [
                    "123456789012345678",
                    "987654321098765432",
                    "555555555555555555",
                ],
                "total_amount": 50000,  # 500.00 元
                "status": "open",
                "guild_id": "111222333444555666",
                "channel_id": "777888999000111222",
            }
        }
    }

    title: str = Field(..., description="帳單標題", min_length=1, max_length=200)
    description: str = Field(default="", description="帳單描述", max_length=1000)
    creator_id: str = Field(..., description="建立者 Discord ID")
    participants: List[str] = Field(
        default_factory=list, description="參與者 Discord ID 列表"
    )
    total_amount: int = Field(default=0, description="總金額(分為單位)", ge=0)
    status: BillStatus = Field(default=BillStatus.OPEN, description="帳單狀態")
    guild_id: Optional[str] = Field(None, description="Discord 伺服器 ID")
    channel_id: Optional[str] = Field(None, description="Discord 頻道 ID")


class BillCreate(BaseDBModel):
    """建立帳單的請求模型"""

    title: str = Field(..., min_length=1, max_length=200)
    description: str = Field(default="", max_length=1000)
    participants: List[str] = Field(default_factory=list)
    guild_id: Optional[str] = None
    channel_id: Optional[str] = None


class BillUpdate(BaseDBModel):
    """更新帳單的請求模型"""

    title: str | None = Field(None, min_length=1, max_length=200)
    description: str | None = Field(None, max_length=1000)
    participants: List[str] | None = None
    status: BillStatus | None = None


class BillResponse(BaseDBModel):
    """API 回應的帳單模型"""

    id: PyObjectId = Field(..., alias="_id")
    title: str
    description: str
    creator_id: str
    participants: List[str]
    total_amount: int
    status: BillStatus
    guild_id: Optional[str]
    channel_id: Optional[str]
    created_at: datetime
    updated_at: datetime


class BillDetailResponse(BillResponse):
    """帳單詳情回應(包含項目列表)"""

    items: List[dict] = Field(default_factory=list, description="項目列表")
