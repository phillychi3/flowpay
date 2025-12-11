from fastapi import APIRouter, HTTPException, Header, Depends
from typing import Optional

from models.auth import AuthURLResponse, LoginResponse
from models.user import User, UserResponse
from services.auth_service import AuthService
from services.jwt_service import JWTService
from services.user_service import UserService

router = APIRouter(prefix="/auth", tags=["認證"])


@router.get("/discord/login", response_model=AuthURLResponse)
async def get_discord_login_url():
    """
    取得 Discord OAuth2 授權 URL

    使用者點擊登入按鈕後,前端呼叫此端點取得授權 URL,
    然後將使用者重導向至該 URL 進行 Discord 授權。

    Returns:
        AuthURLResponse: 包含 Discord OAuth2 授權 URL
    """
    auth_url = AuthService.get_authorization_url()
    return AuthURLResponse(auth_url=auth_url)


@router.get("/discord/callback", response_model=LoginResponse)
async def discord_callback(code: str):
    """
    處理 Discord OAuth2 回調

    Discord 授權完成後會重導向至此端點,攜帶 authorization code。
    此端點會:
    1. 使用 code 交換 Discord access token
    2. 使用 access token 取得 Discord 使用者資訊
    3. 建立或更新使用者到資料庫
    4. 生成 JWT token
    5. 返回 JWT token 和使用者資訊

    Args:
        code: Discord 授權 code

    Returns:
        LoginResponse: 包含 JWT token 和使用者資訊

    Raises:
        HTTPException 400: code 無效或 Discord API 錯誤
        HTTPException 500: 內部伺服器錯誤
    """
    try:
        access_token = await AuthService.exchange_code(code)

        discord_user = await AuthService.get_discord_user(access_token)

        username = discord_user["username"]
        if discord_user.get("discriminator") and discord_user["discriminator"] != "0":
            username = f"{discord_user['username']}#{discord_user['discriminator']}"

        user_dict = await UserService.create_or_update_user(
            discord_id=discord_user["id"],
            username=username,
            avatar=discord_user.get("avatar"),
            email=discord_user.get("email"),
        )

        user = User.model_validate(user_dict)

        jwt_token = JWTService.create_access_token(
            user_id=str(user.id),
            discord_id=user.discord_id,
            username=user.username,
            discord_access_token=access_token,
        )

        user_response = {
            "id": str(user.id),
            "discord_id": user.discord_id,
            "username": user.username,
            "avatar": user.avatar,
            "email": user.email,
        }

        return LoginResponse(
            access_token=jwt_token,
            token_type="bearer",
            user=user_response,
        )

    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"OAuth2 認證失敗: {str(e)}") from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"內部伺服器錯誤: {str(e)}") from e


async def get_current_user(authorization: str = Header(None)) -> User:
    """
    從 JWT Token 提取當前使用者 (Dependency)

    此 dependency 用於需要認證的端點,會從 Authorization header 中
    提取 JWT token,驗證 token,並返回當前使用者物件。

    Args:
        authorization: Authorization header (格式: "Bearer {token}")

    Returns:
        User: 當前使用者物件

    Raises:
        HTTPException 401: Token 缺少、無效或過期
        HTTPException 404: 使用者不存在
    """
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid token")

    token = authorization.split(" ")[1]

    try:
        payload = JWTService.verify_token(token)
        user_id = payload.get("user_id")

        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid token payload")

        user_dict = await UserService.get_user_by_id(user_id)

        if not user_dict:
            raise HTTPException(status_code=404, detail="User not found")

        user = User.model_validate(user_dict)
        return user

    except ValueError as e:
        raise HTTPException(
            status_code=401, detail=f"Token validation failed: {str(e)}"
        ) from e


@router.get("/discord/user", response_model=UserResponse)
async def get_authenticated_user(current_user: User = Depends(get_current_user)):
    """
    取得當前認證使用者資訊

    需要在 Authorization header 帶入有效的 JWT token。

    Args:
        current_user: 當前使用者 (由 get_current_user dependency 注入)

    Returns:
        UserResponse: 使用者資訊
    """
    return UserResponse(
        discord_id=current_user.discord_id,
        username=current_user.username,
        avatar=current_user.avatar,
    )
