from typing import Optional, List
from bson import ObjectId

from models import UserInDB
from database import get_users_collection


class UserService:
    """使用者服務"""

    @staticmethod
    async def create_or_update_user(
        discord_id: str,
        username: str,
        discriminator: str = "0",
        avatar: Optional[str] = None,
        email: Optional[str] = None,
    ) -> dict:
        """建立或更新使用者（用於 Discord OAuth）"""
        collection = get_users_collection()

        # 檢查使用者是否已存在
        existing_user = await collection.find_one({"discord_id": discord_id})

        user_data = {
            "username": username,
            "discriminator": discriminator,
            "avatar": avatar,
            "email": email,
        }

        if existing_user:
            # 更新現有使用者
            await collection.update_one({"discord_id": discord_id}, {"$set": user_data})
            return await collection.find_one({"discord_id": discord_id})
        else:
            # 建立新使用者
            user = UserInDB(
                discord_id=discord_id,
                username=username,
                discriminator=discriminator,
                avatar=avatar,
                email=email,
            )
            result = await collection.insert_one(
                user.model_dump(by_alias=True, exclude={"id"})
            )
            return await collection.find_one({"_id": result.inserted_id})

    @staticmethod
    async def get_user_by_id(user_id: str) -> Optional[dict]:
        """根據 MongoDB ID 取得使用者"""
        collection = get_users_collection()
        user = await collection.find_one({"_id": ObjectId(user_id)})
        return user

    @staticmethod
    async def get_user_by_discord_id(discord_id: str) -> Optional[dict]:
        """根據 Discord ID 取得使用者"""
        collection = get_users_collection()
        user = await collection.find_one({"discord_id": discord_id})
        return user

    @staticmethod
    async def list_users(skip: int = 0, limit: int = 100) -> List[dict]:
        """列出所有使用者"""
        collection = get_users_collection()
        users = await collection.find().skip(skip).limit(limit).to_list(limit)
        return users

    @staticmethod
    async def get_users_by_ids(user_ids: List[str]) -> List[dict]:
        """根據多個 Discord ID 批次取得使用者"""
        collection = get_users_collection()
        users = await collection.find({"discord_id": {"$in": user_ids}}).to_list(None)
        return users
