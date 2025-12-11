"""
BillService 單元測試
"""

import pytest
from unittest.mock import AsyncMock, MagicMock
from bson import ObjectId

from services.bill_service import BillService
from models import BillCreate, BillUpdate, BillStatus


@pytest.mark.asyncio
class TestBillService:
    """BillService 測試類別"""

    async def test_create_bill(self, mocker, mock_bills_collection, sample_bill_data):
        """測試建立新帳單"""
        # Mock get_bills_collection
        mocker.patch(
            "services.bill_service.get_bills_collection",
            return_value=mock_bills_collection,
        )

        # 模擬 insert_one 結果
        mock_result = MagicMock()
        mock_result.inserted_id = sample_bill_data["_id"]
        mock_bills_collection.insert_one.return_value = mock_result
        mock_bills_collection.find_one.return_value = sample_bill_data

        # 執行測試
        bill_data = BillCreate(
            title="週末聚餐",
            description="朋友聚會吃飯",
            participants=["123456789012345678"],
            guild_id="111222333444555666",
            channel_id="777888999000111222",
        )
        result = await BillService.create_bill(
            bill_data, creator_id="123456789012345678"
        )

        # 驗證
        assert result["title"] == "週末聚餐"
        assert result["creator_id"] == "123456789012345678"
        mock_bills_collection.insert_one.assert_called_once()

    async def test_get_bill(self, mocker, mock_bills_collection, sample_bill_data):
        """測試取得單一帳單"""
        # Mock get_bills_collection
        mocker.patch(
            "services.bill_service.get_bills_collection",
            return_value=mock_bills_collection,
        )

        mock_bills_collection.find_one.return_value = sample_bill_data

        # 執行測試
        bill_id = str(sample_bill_data["_id"])
        result = await BillService.get_bill(bill_id)

        # 驗證
        assert result is not None
        assert result["_id"] == sample_bill_data["_id"]
        mock_bills_collection.find_one.assert_called_once_with(
            {"_id": ObjectId(bill_id)}
        )

    async def test_get_bill_not_found(self, mocker, mock_bills_collection):
        """測試取得不存在的帳單"""
        # Mock get_bills_collection
        mocker.patch(
            "services.bill_service.get_bills_collection",
            return_value=mock_bills_collection,
        )

        mock_bills_collection.find_one.return_value = None

        # 執行測試
        result = await BillService.get_bill("507f1f77bcf86cd799439999")

        # 驗證
        assert result is None

    async def test_get_bill_with_items(
        self,
        mocker,
        mock_bills_collection,
        mock_items_collection,
        sample_bill_data,
        sample_item_data,
    ):
        """測試取得帳單及其項目"""
        # Mock collections
        mocker.patch(
            "services.bill_service.get_bills_collection",
            return_value=mock_bills_collection,
        )
        mocker.patch(
            "services.bill_service.get_items_collection",
            return_value=mock_items_collection,
        )

        mock_bills_collection.find_one.return_value = sample_bill_data

        # 模擬項目查詢
        items_list = [sample_item_data]
        mock_find = mock_items_collection.find.return_value
        mock_find.to_list.return_value = items_list

        # 執行測試
        bill_id = str(sample_bill_data["_id"])
        result = await BillService.get_bill_with_items(bill_id)

        # 驗證
        assert result is not None
        assert "items" in result
        assert len(result["items"]) == 1
        assert result["items"][0]["name"] == "午餐"

    async def test_list_bills(self, mocker, mock_bills_collection, sample_bill_data):
        """測試列出帳單"""
        # Mock get_bills_collection
        mocker.patch(
            "services.bill_service.get_bills_collection",
            return_value=mock_bills_collection,
        )

        # 模擬返回帳單列表
        bills_list = [sample_bill_data]
        mock_find = mock_bills_collection.find.return_value
        mock_find.skip.return_value.limit.return_value.to_list.return_value = bills_list

        # 執行測試
        result = await BillService.list_bills(skip=0, limit=10)

        # 驗證
        assert len(result) == 1
        assert result[0]["title"] == "週末聚餐"

    async def test_list_bills_by_user(
        self, mocker, mock_bills_collection, sample_bill_data
    ):
        """測試根據使用者過濾帳單"""
        # Mock get_bills_collection
        mocker.patch(
            "services.bill_service.get_bills_collection",
            return_value=mock_bills_collection,
        )

        # 模擬返回帳單列表
        bills_list = [sample_bill_data]
        mock_find = mock_bills_collection.find.return_value
        mock_find.skip.return_value.limit.return_value.to_list.return_value = bills_list

        # 執行測試
        result = await BillService.list_bills(user_id="123456789012345678")

        # 驗證
        assert len(result) == 1
        # 驗證查詢包含 $or 條件
        call_args = mock_bills_collection.find.call_args[0][0]
        assert "$or" in call_args

    async def test_update_bill(self, mocker, mock_bills_collection, sample_bill_data):
        """測試更新帳單"""
        # Mock get_bills_collection
        mocker.patch(
            "services.bill_service.get_bills_collection",
            return_value=mock_bills_collection,
        )

        updated_data = sample_bill_data.copy()
        updated_data["title"] = "更新後的標題"

        mock_bills_collection.find_one.return_value = updated_data

        # 執行測試
        bill_id = str(sample_bill_data["_id"])
        update_data = BillUpdate(title="更新後的標題")
        result = await BillService.update_bill(bill_id, update_data)

        # 驗證
        assert result["title"] == "更新後的標題"
        mock_bills_collection.update_one.assert_called_once()

    async def test_delete_bill(
        self, mocker, mock_bills_collection, mock_items_collection
    ):
        """測試刪除帳單"""
        # Mock collections
        mocker.patch(
            "services.bill_service.get_bills_collection",
            return_value=mock_bills_collection,
        )
        mocker.patch(
            "services.bill_service.get_items_collection",
            return_value=mock_items_collection,
        )

        # 模擬刪除結果
        mock_result = MagicMock()
        mock_result.deleted_count = 1
        mock_bills_collection.delete_one.return_value = mock_result

        # 執行測試
        result = await BillService.delete_bill("507f1f77bcf86cd799439011")

        # 驗證
        assert result is True
        mock_items_collection.delete_many.assert_called_once()
        mock_bills_collection.delete_one.assert_called_once()

    async def test_add_participant(
        self, mocker, mock_bills_collection, sample_bill_data
    ):
        """測試添加參與者"""
        # Mock get_bills_collection
        mocker.patch(
            "services.bill_service.get_bills_collection",
            return_value=mock_bills_collection,
        )

        updated_data = sample_bill_data.copy()
        updated_data["participants"].append("555555555555555555")

        mock_bills_collection.find_one.return_value = updated_data

        # 執行測試
        bill_id = str(sample_bill_data["_id"])
        result = await BillService.add_participant(bill_id, "555555555555555555")

        # 驗證
        assert "555555555555555555" in result["participants"]
        mock_bills_collection.update_one.assert_called_once()

    async def test_remove_participant(
        self, mocker, mock_bills_collection, sample_bill_data
    ):
        """測試移除參與者"""
        # Mock get_bills_collection
        mocker.patch(
            "services.bill_service.get_bills_collection",
            return_value=mock_bills_collection,
        )

        updated_data = sample_bill_data.copy()
        updated_data["participants"] = ["123456789012345678"]

        mock_bills_collection.find_one.return_value = updated_data

        # 執行測試
        bill_id = str(sample_bill_data["_id"])
        result = await BillService.remove_participant(bill_id, "987654321098765432")

        # 驗證
        assert "987654321098765432" not in result["participants"]
        mock_bills_collection.update_one.assert_called_once()

    async def test_recalculate_total(
        self, mocker, mock_bills_collection, mock_items_collection, sample_bill_data
    ):
        """測試重新計算帳單總金額"""
        # Mock collections
        mocker.patch(
            "services.bill_service.get_bills_collection",
            return_value=mock_bills_collection,
        )
        mocker.patch(
            "services.bill_service.get_items_collection",
            return_value=mock_items_collection,
        )

        # 模擬 aggregate 結果
        aggregate_result = [{"_id": None, "total": 15000}]
        mock_aggregate = mock_items_collection.aggregate.return_value
        mock_aggregate.to_list.return_value = aggregate_result

        updated_data = sample_bill_data.copy()
        updated_data["total_amount"] = 15000
        mock_bills_collection.find_one.return_value = updated_data

        # 執行測試
        bill_id = str(sample_bill_data["_id"])
        result = await BillService.recalculate_total(bill_id)

        # 驗證
        assert result["total_amount"] == 15000
        mock_items_collection.aggregate.assert_called_once()
        mock_bills_collection.update_one.assert_called_once()
