"""
ItemService 單元測試
"""

import pytest
from unittest.mock import AsyncMock, MagicMock
from bson import ObjectId

from services.item_service import ItemService
from models import ItemCreate, ItemUpdate, SplitMethod


@pytest.mark.asyncio
class TestItemService:
    """ItemService 測試類別"""

    async def test_create_item(self, mocker, mock_items_collection, sample_item_data):
        """測試建立新項目"""
        # Mock collections
        mocker.patch(
            "services.item_service.get_items_collection",
            return_value=mock_items_collection,
        )
        # Mock BillService.recalculate_total
        mock_recalculate = mocker.patch(
            "services.item_service.BillService.recalculate_total",
            return_value=AsyncMock(),
        )

        # 模擬 insert_one 結果
        mock_result = MagicMock()
        mock_result.inserted_id = sample_item_data["_id"]
        mock_items_collection.insert_one.return_value = mock_result
        mock_items_collection.find_one.return_value = sample_item_data

        # 執行測試
        from models import ItemParticipant

        item_data = ItemCreate(
            name="午餐",
            amount=15000,
            payer_id="123456789012345678",
            split_method=SplitMethod.EQUAL,
            participants=[
                ItemParticipant(user_id="123456789012345678", shares=1.0),
                ItemParticipant(user_id="987654321098765432", shares=1.0),
            ],
        )
        bill_id = "507f1f77bcf86cd799439011"
        result = await ItemService.create_item(bill_id, item_data)

        # 驗證
        assert result["name"] == "午餐"
        assert result["amount"] == 15000
        mock_items_collection.insert_one.assert_called_once()
        mock_recalculate.assert_called_once_with(bill_id)

    async def test_get_item(self, mocker, mock_items_collection, sample_item_data):
        """測試取得單一項目"""
        # Mock get_items_collection
        mocker.patch(
            "services.item_service.get_items_collection",
            return_value=mock_items_collection,
        )

        mock_items_collection.find_one.return_value = sample_item_data

        # 執行測試
        item_id = str(sample_item_data["_id"])
        result = await ItemService.get_item(item_id)

        # 驗證
        assert result is not None
        assert result["_id"] == sample_item_data["_id"]
        mock_items_collection.find_one.assert_called_once_with(
            {"_id": ObjectId(item_id)}
        )

    async def test_get_item_not_found(self, mocker, mock_items_collection):
        """測試取得不存在的項目"""
        # Mock get_items_collection
        mocker.patch(
            "services.item_service.get_items_collection",
            return_value=mock_items_collection,
        )

        mock_items_collection.find_one.return_value = None

        # 執行測試
        result = await ItemService.get_item("507f1f77bcf86cd799439999")

        # 驗證
        assert result is None

    async def test_list_items_by_bill(
        self, mocker, mock_items_collection, sample_item_data
    ):
        """測試列出帳單的所有項目"""
        # Mock get_items_collection
        mocker.patch(
            "services.item_service.get_items_collection",
            return_value=mock_items_collection,
        )

        # 模擬返回項目列表
        items_list = [sample_item_data]
        mock_find = mock_items_collection.find.return_value
        mock_find.to_list.return_value = items_list

        # 執行測試
        bill_id = "507f1f77bcf86cd799439011"
        result = await ItemService.list_items_by_bill(bill_id)

        # 驗證
        assert len(result) == 1
        assert result[0]["name"] == "午餐"
        mock_items_collection.find.assert_called_once_with(
            {"bill_id": ObjectId(bill_id)}
        )

    async def test_update_item(self, mocker, mock_items_collection, sample_item_data):
        """測試更新項目"""
        # Mock collections
        mocker.patch(
            "services.item_service.get_items_collection",
            return_value=mock_items_collection,
        )
        # Mock BillService.recalculate_total
        mock_recalculate = mocker.patch(
            "services.item_service.BillService.recalculate_total",
            return_value=AsyncMock(),
        )

        # 模擬 get_item 返回原項目
        updated_data = sample_item_data.copy()
        updated_data["amount"] = 20000

        mock_items_collection.find_one.side_effect = [sample_item_data, updated_data]

        # 執行測試
        item_id = str(sample_item_data["_id"])
        update_data = ItemUpdate(amount=20000)
        result = await ItemService.update_item(item_id, update_data)

        # 驗證
        assert result["amount"] == 20000
        mock_items_collection.update_one.assert_called_once()
        mock_recalculate.assert_called_once()

    async def test_update_item_not_found(self, mocker, mock_items_collection):
        """測試更新不存在的項目"""
        # Mock get_items_collection
        mocker.patch(
            "services.item_service.get_items_collection",
            return_value=mock_items_collection,
        )

        mock_items_collection.find_one.return_value = None

        # 執行測試
        update_data = ItemUpdate(amount=20000)
        result = await ItemService.update_item("507f1f77bcf86cd799439999", update_data)

        # 驗證
        assert result is None

    async def test_delete_item(self, mocker, mock_items_collection, sample_item_data):
        """測試刪除項目"""
        # Mock collections
        mocker.patch(
            "services.item_service.get_items_collection",
            return_value=mock_items_collection,
        )
        # Mock BillService.recalculate_total
        mock_recalculate = mocker.patch(
            "services.item_service.BillService.recalculate_total",
            return_value=AsyncMock(),
        )

        # 模擬 get_item 返回項目
        mock_items_collection.find_one.return_value = sample_item_data

        # 模擬刪除結果
        mock_result = MagicMock()
        mock_result.deleted_count = 1
        mock_items_collection.delete_one.return_value = mock_result

        # 執行測試
        item_id = str(sample_item_data["_id"])
        result = await ItemService.delete_item(item_id)

        # 驗證
        assert result is True
        mock_items_collection.delete_one.assert_called_once()
        mock_recalculate.assert_called_once()

    async def test_delete_item_not_found(self, mocker, mock_items_collection):
        """測試刪除不存在的項目"""
        # Mock get_items_collection
        mocker.patch(
            "services.item_service.get_items_collection",
            return_value=mock_items_collection,
        )

        mock_items_collection.find_one.return_value = None

        # 執行測試
        result = await ItemService.delete_item("507f1f77bcf86cd799439999")

        # 驗證
        assert result is False
