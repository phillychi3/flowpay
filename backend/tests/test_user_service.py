"""
UserService 單元測試
"""

import pytest
from unittest.mock import AsyncMock, MagicMock
from bson import ObjectId

from services.user_service import UserService


@pytest.mark.asyncio
class TestUserService:
    """UserService 測試類別"""

    async def test_create_or_update_user_new_user(
        self, mocker, mock_users_collection, sample_user_data
    ):
        """測試建立新使用者"""
        # Mock get_users_collection
        mocker.patch(
            "services.user_service.get_users_collection",
            return_value=mock_users_collection,
        )

        # 模擬不存在的使用者
        mock_users_collection.find_one.return_value = None

        # 模擬 insert_one 結果
        mock_result = MagicMock()
        mock_result.inserted_id = sample_user_data["_id"]
        mock_users_collection.insert_one.return_value = mock_result

        # 模擬第二次 find_one 返回新建立的使用者
        mock_users_collection.find_one.side_effect = [None, sample_user_data]

        # 執行測試
        result = await UserService.create_or_update_user(
            discord_id="123456789012345678",
            username="testuser",
            discriminator="1234",
            avatar="avatar_hash",
            email="test@example.com",
        )

        # 驗證
        assert result["discord_id"] == "123456789012345678"
        assert result["username"] == "testuser"
        mock_users_collection.insert_one.assert_called_once()

    async def test_create_or_update_user_existing_user(
        self, mocker, mock_users_collection, sample_user_data
    ):
        """測試更新現有使用者"""
        # Mock get_users_collection
        mocker.patch(
            "services.user_service.get_users_collection",
            return_value=mock_users_collection,
        )

        # 模擬已存在的使用者
        updated_data = sample_user_data.copy()
        updated_data["username"] = "updateduser"

        mock_users_collection.find_one.side_effect = [sample_user_data, updated_data]

        # 執行測試
        result = await UserService.create_or_update_user(
            discord_id="123456789012345678",
            username="updateduser",
            discriminator="1234",
        )

        # 驗證
        assert result["username"] == "updateduser"
        mock_users_collection.update_one.assert_called_once()

    async def test_get_user_by_id(
        self, mocker, mock_users_collection, sample_user_data
    ):
        """測試根據 MongoDB ID 取得使用者"""
        # Mock get_users_collection
        mocker.patch(
            "services.user_service.get_users_collection",
            return_value=mock_users_collection,
        )

        mock_users_collection.find_one.return_value = sample_user_data

        # 執行測試
        user_id = str(sample_user_data["_id"])
        result = await UserService.get_user_by_id(user_id)

        # 驗證
        assert result is not None
        assert result["_id"] == sample_user_data["_id"]
        mock_users_collection.find_one.assert_called_once_with(
            {"_id": ObjectId(user_id)}
        )

    async def test_get_user_by_id_not_found(self, mocker, mock_users_collection):
        """測試取得不存在的使用者"""
        # Mock get_users_collection
        mocker.patch(
            "services.user_service.get_users_collection",
            return_value=mock_users_collection,
        )

        mock_users_collection.find_one.return_value = None

        # 執行測試
        result = await UserService.get_user_by_id("507f1f77bcf86cd799439999")

        # 驗證
        assert result is None

    async def test_get_user_by_discord_id(
        self, mocker, mock_users_collection, sample_user_data
    ):
        """測試根據 Discord ID 取得使用者"""
        # Mock get_users_collection
        mocker.patch(
            "services.user_service.get_users_collection",
            return_value=mock_users_collection,
        )

        mock_users_collection.find_one.return_value = sample_user_data

        # 執行測試
        result = await UserService.get_user_by_discord_id("123456789012345678")

        # 驗證
        assert result is not None
        assert result["discord_id"] == "123456789012345678"
        mock_users_collection.find_one.assert_called_once_with(
            {"discord_id": "123456789012345678"}
        )

    async def test_list_users(self, mocker, mock_users_collection, sample_user_data):
        """測試列出使用者（分頁）"""
        # Mock get_users_collection
        mocker.patch(
            "services.user_service.get_users_collection",
            return_value=mock_users_collection,
        )

        # 模擬返回使用者列表
        users_list = [sample_user_data]
        mock_find = mock_users_collection.find.return_value
        mock_find.skip.return_value.limit.return_value.to_list.return_value = users_list

        # 執行測試
        result = await UserService.list_users(skip=0, limit=10)

        # 驗證
        assert len(result) == 1
        assert result[0]["discord_id"] == "123456789012345678"
        mock_users_collection.find.assert_called_once()

    async def test_get_users_by_ids(
        self, mocker, mock_users_collection, sample_user_data
    ):
        """測試批次取得使用者"""
        # Mock get_users_collection
        mocker.patch(
            "services.user_service.get_users_collection",
            return_value=mock_users_collection,
        )

        # 模擬返回使用者列表
        users_list = [sample_user_data]
        mock_find = mock_users_collection.find.return_value
        mock_find.to_list.return_value = users_list

        # 執行測試
        user_ids = ["123456789012345678", "987654321098765432"]
        result = await UserService.get_users_by_ids(user_ids)

        # 驗證
        assert len(result) == 1
        assert result[0]["discord_id"] == "123456789012345678"
        mock_users_collection.find.assert_called_once_with(
            {"discord_id": {"$in": user_ids}}
        )
