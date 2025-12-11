from typing import List
from bson import ObjectId
from collections import defaultdict

from models import Settlement, UserBalance, Transaction, SplitMethod
from database import get_settlements_collection
from services.bill_service import BillService
from services.item_service import ItemService


class SettlementService:
    """結算服務"""

    @staticmethod
    def calculate_user_balances(items: List[dict]) -> List[UserBalance]:
        """計算每個使用者的餘額"""
        user_paid = defaultdict(int)  # 使用者實際支付的金額
        user_should_pay = defaultdict(int)  # 使用者應該支付的金額

        for item in items:
            amount = item["amount"]
            payer_id = item["payer_id"]
            split_method = item["split_method"]
            participants = item.get("participants", [])

            # 記錄付款人實際支付的金額
            user_paid[payer_id] += amount

            # 根據分攤方式計算每人應付金額
            if split_method == SplitMethod.EQUAL:
                # 平均分攤
                if participants:
                    per_person = amount // len(participants)
                    for p in participants:
                        user_should_pay[p["user_id"]] += per_person
                else:
                    user_should_pay[payer_id] += amount

            elif split_method == SplitMethod.CUSTOM:
                # 自訂份數
                if participants:
                    total_shares = sum(p["shares"] for p in participants)
                    for p in participants:
                        share_amount = int(amount * (p["shares"] / total_shares))
                        user_should_pay[p["user_id"]] += share_amount
                else:
                    user_should_pay[payer_id] += amount

            elif split_method == SplitMethod.RATIO:
                # 按比例(與 CUSTOM 相同實作)
                if participants:
                    total_ratio = sum(p["shares"] for p in participants)
                    for p in participants:
                        ratio_amount = int(amount * (p["shares"] / total_ratio))
                        user_should_pay[p["user_id"]] += ratio_amount
                else:
                    user_should_pay[payer_id] += amount

        # 計算所有涉及的使用者
        all_users = set(user_paid.keys()) | set(user_should_pay.keys())

        # 建立餘額列表
        balances = []
        for user_id in all_users:
            paid = user_paid.get(user_id, 0)
            should_pay = user_should_pay.get(user_id, 0)
            balance = paid - should_pay  # 正數表示應收，負數表示應付

            balances.append(
                UserBalance(
                    user_id=user_id, paid=paid, should_pay=should_pay, balance=balance
                )
            )

        return balances

    @staticmethod
    def optimize_transactions(balances: List[UserBalance]) -> List[Transaction]:
        """優化轉帳交易（使用貪婪算法減少交易次數）"""
        # 分離債權人和債務人
        creditors = []  # 應收款的人
        debtors = []  # 應付款的人

        for balance in balances:
            if balance.balance > 0:
                creditors.append(
                    {"user_id": balance.user_id, "amount": balance.balance}
                )
            elif balance.balance < 0:
                debtors.append(
                    {"user_id": balance.user_id, "amount": abs(balance.balance)}
                )

        # 排序：金額大的優先
        creditors.sort(key=lambda x: x["amount"], reverse=True)
        debtors.sort(key=lambda x: x["amount"], reverse=True)

        transactions = []
        i, j = 0, 0

        while i < len(creditors) and j < len(debtors):
            creditor = creditors[i]
            debtor = debtors[j]

            # 決定轉帳金額
            transfer_amount = min(creditor["amount"], debtor["amount"])

            transactions.append(
                Transaction(
                    from_user_id=debtor["user_id"],
                    to_user_id=creditor["user_id"],
                    amount=transfer_amount,
                )
            )

            # 更新剩餘金額
            creditor["amount"] -= transfer_amount
            debtor["amount"] -= transfer_amount

            # 移動到下一個
            if creditor["amount"] == 0:
                i += 1
            if debtor["amount"] == 0:
                j += 1

        return transactions

    @staticmethod
    async def create_settlement(bill_id: str) -> dict:
        """為帳單建立結算"""
        # 取得帳單所有項目
        items = await ItemService.list_items_by_bill(bill_id)

        if not items:
            raise ValueError("帳單沒有任何項目")

        # 計算餘額
        balances = SettlementService.calculate_user_balances(items)

        # 優化交易
        transactions = SettlementService.optimize_transactions(balances)

        # 儲存結算記錄
        collection = get_settlements_collection()

        settlement = Settlement(
            bill_id=ObjectId(bill_id), balances=balances, transactions=transactions
        )

        result = await collection.insert_one(
            settlement.model_dump(by_alias=True, exclude={"id"})
        )
        created_settlement = await collection.find_one({"_id": result.inserted_id})

        # 更新帳單狀態為已結算
        from models import BillUpdate, BillStatus

        await BillService.update_bill(bill_id, BillUpdate(status=BillStatus.SETTLED))

        return created_settlement

    @staticmethod
    async def get_settlement(settlement_id: str) -> dict:
        """取得結算記錄"""
        collection = get_settlements_collection()
        settlement = await collection.find_one({"_id": ObjectId(settlement_id)})
        return settlement

    @staticmethod
    async def get_settlement_by_bill(bill_id: str) -> dict:
        """根據帳單 ID 取得結算記錄"""
        collection = get_settlements_collection()
        # 同時查詢 ObjectId 和字串格式
        settlement = await collection.find_one(
            {"$or": [{"bill_id": ObjectId(bill_id)}, {"bill_id": bill_id}]}
        )
        return settlement
