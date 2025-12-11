"""
SettlementService 單元測試
"""

import pytest
from unittest.mock import AsyncMock, MagicMock
from bson import ObjectId

from services.settlement_service import SettlementService
from models import SplitMethod


@pytest.mark.asyncio
class TestSettlementService:
    """SettlementService 測試類別"""

    def test_calculate_user_balances_equal_split(self):
        """測試計算餘額 - 平均分攤"""
        # 準備測試資料
        items = [
            {
                "amount": 10000,
                "payer_id": "user1",
                "split_method": SplitMethod.EQUAL,
                "participants": [
                    {"user_id": "user1", "shares": 1.0},
                    {"user_id": "user2", "shares": 1.0},
                ],
            }
        ]

        # 執行測試
        balances = SettlementService.calculate_user_balances(items)

        # 驗證
        assert len(balances) == 2
        user1_balance = next(b for b in balances if b.user_id == "user1")
        user2_balance = next(b for b in balances if b.user_id == "user2")

        assert user1_balance.paid == 10000
        assert user1_balance.should_pay == 5000
        assert user1_balance.balance == 5000  # 應收 5000

        assert user2_balance.paid == 0
        assert user2_balance.should_pay == 5000
        assert user2_balance.balance == -5000  # 應付 5000

    def test_calculate_user_balances_custom_shares(self):
        """測試計算餘額 - 自訂份數"""
        # 準備測試資料: user1 付了 10000, 但 user1 要 2 份, user2 要 1 份
        items = [
            {
                "amount": 10000,
                "payer_id": "user1",
                "split_method": SplitMethod.CUSTOM,
                "participants": [
                    {"user_id": "user1", "shares": 2.0},
                    {"user_id": "user2", "shares": 1.0},
                ],
            }
        ]

        # 執行測試
        balances = SettlementService.calculate_user_balances(items)

        # 驗證
        assert len(balances) == 2
        user1_balance = next(b for b in balances if b.user_id == "user1")
        user2_balance = next(b for b in balances if b.user_id == "user2")

        # user1 應付 2/3 = 6666, 實付 10000, 應收 3333
        assert user1_balance.paid == 10000
        assert user1_balance.should_pay == 6666
        assert user1_balance.balance == 3334

        # user2 應付 1/3 = 3333
        assert user2_balance.paid == 0
        assert user2_balance.should_pay == 3333
        assert user2_balance.balance == -3333

    def test_calculate_user_balances_ratio_split(self):
        """測試計算餘額 - 按比例分攤"""
        # 準備測試資料
        items = [
            {
                "amount": 10000,
                "payer_id": "user1",
                "split_method": SplitMethod.RATIO,
                "participants": [
                    {"user_id": "user1", "shares": 3.0},
                    {"user_id": "user2", "shares": 2.0},
                    {"user_id": "user3", "shares": 1.0},
                ],
            }
        ]

        # 執行測試
        balances = SettlementService.calculate_user_balances(items)

        # 驗證
        assert len(balances) == 3
        user1_balance = next(b for b in balances if b.user_id == "user1")
        user2_balance = next(b for b in balances if b.user_id == "user2")
        user3_balance = next(b for b in balances if b.user_id == "user3")

        # user1 應付 3/6 = 5000, 實付 10000, 應收 5000
        assert user1_balance.paid == 10000
        assert user1_balance.should_pay == 5000
        assert user1_balance.balance == 5000

        # user2 應付 2/6 = 3333
        assert user2_balance.paid == 0
        assert user2_balance.should_pay == 3333
        assert user2_balance.balance == -3333

        # user3 應付 1/6 = 1666
        assert user3_balance.paid == 0
        assert user3_balance.should_pay == 1666
        assert user3_balance.balance == -1666

    def test_calculate_user_balances_multiple_items(self):
        """測試計算餘額 - 多項目累加"""
        # 準備測試資料: 兩個項目
        items = [
            {
                "amount": 10000,
                "payer_id": "user1",
                "split_method": SplitMethod.EQUAL,
                "participants": [
                    {"user_id": "user1", "shares": 1.0},
                    {"user_id": "user2", "shares": 1.0},
                ],
            },
            {
                "amount": 6000,
                "payer_id": "user2",
                "split_method": SplitMethod.EQUAL,
                "participants": [
                    {"user_id": "user1", "shares": 1.0},
                    {"user_id": "user2", "shares": 1.0},
                ],
            },
        ]

        # 執行測試
        balances = SettlementService.calculate_user_balances(items)

        # 驗證
        assert len(balances) == 2
        user1_balance = next(b for b in balances if b.user_id == "user1")
        user2_balance = next(b for b in balances if b.user_id == "user2")

        # user1: 付了 10000, 應付 5000 + 3000 = 8000, 應收 2000
        assert user1_balance.paid == 10000
        assert user1_balance.should_pay == 8000
        assert user1_balance.balance == 2000

        # user2: 付了 6000, 應付 5000 + 3000 = 8000, 應付 2000
        assert user2_balance.paid == 6000
        assert user2_balance.should_pay == 8000
        assert user2_balance.balance == -2000

    def test_calculate_user_balances_payer_is_participant(self):
        """測試計算餘額 - 付款人也是參與者"""
        # 準備測試資料
        items = [
            {
                "amount": 10000,
                "payer_id": "user1",
                "split_method": SplitMethod.EQUAL,
                "participants": [
                    {"user_id": "user1", "shares": 1.0},
                    {"user_id": "user2", "shares": 1.0},
                    {"user_id": "user3", "shares": 1.0},
                ],
            }
        ]

        # 執行測試
        balances = SettlementService.calculate_user_balances(items)

        # 驗證
        assert len(balances) == 3
        user1_balance = next(b for b in balances if b.user_id == "user1")

        # user1 付了 10000, 應付 10000/3 = 3333, 應收 6666
        assert user1_balance.paid == 10000
        assert user1_balance.should_pay == 3333
        assert user1_balance.balance == 6667

    def test_optimize_transactions_simple(self):
        """測試優化轉帳 - 簡單情況"""
        from models import UserBalance

        # 準備測試資料
        balances = [
            UserBalance(user_id="user1", paid=10000, should_pay=5000, balance=5000),
            UserBalance(user_id="user2", paid=0, should_pay=5000, balance=-5000),
        ]

        # 執行測試
        transactions = SettlementService.optimize_transactions(balances)

        # 驗證: 只需一筆轉帳
        assert len(transactions) == 1
        assert transactions[0].from_user_id == "user2"
        assert transactions[0].to_user_id == "user1"
        assert transactions[0].amount == 5000

    def test_optimize_transactions_complex(self):
        """測試優化轉帳 - 複雜情況"""
        from models import UserBalance

        # 準備測試資料: 3 人的情況
        balances = [
            UserBalance(user_id="user1", paid=10000, should_pay=5000, balance=5000),
            UserBalance(user_id="user2", paid=0, should_pay=6000, balance=-6000),
            UserBalance(user_id="user3", paid=3000, should_pay=4000, balance=-1000),
        ]

        # 執行測試
        transactions = SettlementService.optimize_transactions(balances)

        # 驗證: 應該優化成最少的轉帳次數
        assert len(transactions) <= 2  # 最多 2 筆轉帳
        # 驗證總金額正確 - user1 應收 5000, 所以轉帳總額是 5000
        total_transfer = sum(t.amount for t in transactions)
        assert total_transfer == 5000

    async def test_create_settlement(
        self,
        mocker,
        mock_settlements_collection,
        mock_items_collection,
        sample_item_data,
    ):
        """測試建立結算"""
        # Mock collections
        mocker.patch(
            "services.settlement_service.get_settlements_collection",
            return_value=mock_settlements_collection,
        )
        # Mock ItemService.list_items_by_bill
        mock_list_items = mocker.patch(
            "services.settlement_service.ItemService.list_items_by_bill",
            return_value=[sample_item_data],
        )
        # Mock BillService.update_bill
        mock_update_bill = mocker.patch(
            "services.settlement_service.BillService.update_bill",
            return_value=AsyncMock(),
        )

        # 模擬 insert_one 結果
        settlement_id = ObjectId("507f1f77bcf86cd799439014")
        mock_result = MagicMock()
        mock_result.inserted_id = settlement_id
        mock_settlements_collection.insert_one.return_value = mock_result

        mock_settlement = {
            "_id": settlement_id,
            "bill_id": ObjectId("507f1f77bcf86cd799439011"),
            "balances": [],
            "transactions": [],
        }
        mock_settlements_collection.find_one.return_value = mock_settlement

        # 執行測試
        bill_id = "507f1f77bcf86cd799439011"
        result = await SettlementService.create_settlement(bill_id)

        # 驗證
        assert result is not None
        assert result["_id"] == settlement_id
        mock_list_items.assert_called_once_with(bill_id)
        mock_settlements_collection.insert_one.assert_called_once()
        mock_update_bill.assert_called_once()

    async def test_create_settlement_no_items(self, mocker):
        """測試建立結算 - 無項目時拋出錯誤"""
        # Mock ItemService.list_items_by_bill 返回空列表
        mocker.patch(
            "services.settlement_service.ItemService.list_items_by_bill",
            return_value=[],
        )

        # 執行測試並驗證拋出錯誤
        with pytest.raises(ValueError, match="帳單沒有任何項目"):
            await SettlementService.create_settlement("507f1f77bcf86cd799439011")

    async def test_get_settlement(
        self, mocker, mock_settlements_collection, sample_settlement_data
    ):
        """測試取得結算記錄"""
        # Mock get_settlements_collection
        mocker.patch(
            "services.settlement_service.get_settlements_collection",
            return_value=mock_settlements_collection,
        )

        mock_settlements_collection.find_one.return_value = sample_settlement_data

        # 執行測試
        settlement_id = str(sample_settlement_data["_id"])
        result = await SettlementService.get_settlement(settlement_id)

        # 驗證
        assert result is not None
        assert result["_id"] == sample_settlement_data["_id"]

    async def test_get_settlement_by_bill(
        self, mocker, mock_settlements_collection, sample_settlement_data
    ):
        """測試根據帳單 ID 取得結算記錄"""
        # Mock get_settlements_collection
        mocker.patch(
            "services.settlement_service.get_settlements_collection",
            return_value=mock_settlements_collection,
        )

        mock_settlements_collection.find_one.return_value = sample_settlement_data

        # 執行測試
        bill_id = "507f1f77bcf86cd799439011"
        result = await SettlementService.get_settlement_by_bill(bill_id)

        # 驗證
        assert result is not None
        assert result["bill_id"] == ObjectId(bill_id)
        mock_settlements_collection.find_one.assert_called_once_with(
            {"bill_id": ObjectId(bill_id)}
        )
