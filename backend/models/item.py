"""
分帳項目資料模型
"""

from pydantic import Field
from typing import List
from enum import Enum
from .base import BaseDBModel, PyObjectId


class SplitMethod(str, Enum):
    """分攤方式"""

    EQUAL = "equal"  # 平均分攤
    CUSTOM = "custom"  # 自訂份數
    PERCENTAGE = "percentage"  # 按比例


class ItemParticipant(BaseDBModel):
    """項目參與者"""

    model_config = {
        "json_schema_extra": {
            "example": {"user_id": "123456789012345678", "shares": 2.0}
        }
    }

    user_id: str = Field(..., description="使用者 Discord ID")
    shares: float = Field(default=1.0, description="份數或比例")


class Item(BaseDBModel):
    """分帳項目模型"""

    model_config = {
        "json_schema_extra": {
            "example": {
                "bill_id": "507f1f77bcf86cd799439011",
                "name": "午餐",
                "amount": 15000,  # 150.00 元
                "payer_id": "123456789012345678",
                "split_method": "equal",
                "participants": [
                    {"user_id": "123456789012345678", "shares": 1.0},
                    {"user_id": "987654321098765432", "shares": 1.0},
                ],
                "description": "公司聚餐",
            }
        }
    }

    bill_id: PyObjectId = Field(..., description="所屬帳單 ID")
    name: str = Field(..., description="項目名稱", min_length=1, max_length=100)
    amount: int = Field(..., description="金額(分為單位)", ge=0)
    payer_id: str = Field(..., description="付款人 Discord ID")
    split_method: SplitMethod = Field(default=SplitMethod.EQUAL, description="分攤方式")
    participants: List[ItemParticipant] = Field(
        default_factory=list, description="參與者列表"
    )
    description: str = Field(default="", description="項目描述", max_length=500)


class ItemCreate(BaseDBModel):
    """建立項目的請求模型"""

    name: str = Field(..., min_length=1, max_length=100)
    amount: int = Field(..., ge=0)
    payer_id: str
    split_method: SplitMethod = SplitMethod.EQUAL
    participants: List[ItemParticipant] = Field(default_factory=list)
    description: str = Field(default="", max_length=500)


class ItemUpdate(BaseDBModel):
    """更新項目的請求模型"""

    name: str | None = Field(None, min_length=1, max_length=100)
    amount: int | None = Field(None, ge=0)
    payer_id: str | None = None
    split_method: SplitMethod | None = None
    participants: List[ItemParticipant] | None = None
    description: str | None = Field(None, max_length=500)


class ItemResponse(BaseDBModel):
    """API 回應的項目模型"""

    id: PyObjectId = Field(..., alias="_id")
    bill_id: PyObjectId
    name: str
    amount: int
    payer_id: str
    split_method: SplitMethod
    participants: List[ItemParticipant]
    description: str
