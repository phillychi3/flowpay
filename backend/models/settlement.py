from pydantic import Field
from typing import List
from datetime import datetime
from .base import BaseDBModel, PyObjectId


class Transaction(BaseDBModel):
    """轉帳交易"""

    model_config = {
        "json_schema_extra": {
            "example": {
                "from_user_id": "123456789012345678",
                "to_user_id": "987654321098765432",
                "amount": 5000,  # 50.00 元
            }
        }
    }

    from_user_id: str = Field(..., description="付款人 Discord ID")
    to_user_id: str = Field(..., description="收款人 Discord ID")
    amount: int = Field(..., description="金額(分為單位)", ge=0)


class UserBalance(BaseDBModel):
    """使用者餘額資訊"""

    model_config = {
        "json_schema_extra": {
            "example": {
                "user_id": "123456789012345678",
                "paid": 15000,  # 實付 150.00 元
                "should_pay": 10000,  # 應付 100.00 元
                "balance": 5000,  # 應收 50.00 元
            }
        }
    }

    user_id: str = Field(..., description="使用者 Discord ID")
    paid: int = Field(default=0, description="實際支付金額(分)")
    should_pay: int = Field(default=0, description="應付金額(分)")
    balance: int = Field(default=0, description="餘額(正數表示應收,負數表示應付)")


class Settlement(BaseDBModel):
    """結算模型"""

    model_config = {
        "json_schema_extra": {
            "example": {
                "bill_id": "507f1f77bcf86cd799439011",
                "balances": [
                    {
                        "user_id": "123456789012345678",
                        "paid": 15000,
                        "should_pay": 10000,
                        "balance": 5000,
                    },
                    {
                        "user_id": "987654321098765432",
                        "paid": 5000,
                        "should_pay": 10000,
                        "balance": -5000,
                    },
                ],
                "transactions": [
                    {
                        "from_user_id": "987654321098765432",
                        "to_user_id": "123456789012345678",
                        "amount": 5000,
                    }
                ],
            }
        }
    }

    bill_id: PyObjectId = Field(..., description="帳單 ID")
    balances: List[UserBalance] = Field(
        default_factory=list, description="使用者餘額列表"
    )
    transactions: List[Transaction] = Field(
        default_factory=list, description="建議的轉帳交易列表"
    )


class SettlementResponse(BaseDBModel):
    """API 回應的結算模型"""

    id: PyObjectId = Field(..., alias="_id")
    bill_id: PyObjectId
    balances: List[UserBalance]
    transactions: List[Transaction]
    created_at: datetime
