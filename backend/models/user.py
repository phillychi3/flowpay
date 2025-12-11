from pydantic import Field
from typing import Optional
from .base import BaseDBModel


class User(BaseDBModel):
    """使用者模型"""

    model_config = {
        "json_schema_extra": {
            "example": {
                "discord_id": "123456789012345678",
                "username": "user123",
                "discriminator": "0",
                "avatar": "https://cdn.discordapp.com/avatars/123/abc.png",
                "email": "user@example.com",
            }
        }
    }

    discord_id: str = Field(..., description="Discord 使用者 ID")
    username: str = Field(..., description="Discord 使用者名稱")
    discriminator: str = Field(default="0", description="Discord 識別碼")
    avatar: Optional[str] = Field(None, description="頭像 URL")
    email: Optional[str] = Field(None, description="電子郵件")


class UserInDB(User):
    """資料庫中的使用者模型"""

    pass


class UserResponse(BaseDBModel):
    """API 回應的使用者模型"""

    model_config = {
        "json_schema_extra": {
            "example": {
                "discord_id": "123456789012345678",
                "username": "user123",
                "avatar": "https://cdn.discordapp.com/avatars/123/abc.png",
            }
        }
    }

    discord_id: str
    username: str
    avatar: Optional[str] = None
