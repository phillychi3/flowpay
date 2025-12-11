from pydantic import BaseModel, Field
from typing import Optional


class TokenData(BaseModel):
    """JWT Token Payload 資料"""

    user_id: str = Field(..., description="MongoDB 使用者 ID")
    discord_id: str = Field(..., description="Discord 使用者 ID")
    username: str = Field(..., description="Discord 使用者名稱")


class LoginResponse(BaseModel):
    """登入回應資料"""

    access_token: str = Field(..., description="JWT Access Token")
    token_type: str = Field(default="bearer", description="Token 類型")
    user: dict = Field(..., description="使用者資訊")

    model_config = {
        "json_schema_extra": {
            "example": {
                "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "token_type": "bearer",
                "user": {
                    "id": "507f1f77bcf86cd799439011",
                    "discord_id": "123456789012345678",
                    "username": "testuser#1234",
                    "email": "test@example.com",
                },
            }
        }
    }


class AuthURLResponse(BaseModel):
    """Discord OAuth2 授權 URL 回應"""

    auth_url: str = Field(..., description="Discord OAuth2 授權 URL")

    model_config = {
        "json_schema_extra": {
            "example": {
                "auth_url": (
                    "https://discord.com/oauth2/authorize?"
                    "client_id=123456789&redirect_uri=http://localhost:5173/auth/callback"
                    "&response_type=code&scope=identify+email"
                )
            }
        }
    }
