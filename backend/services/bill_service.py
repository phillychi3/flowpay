from typing import List, Optional
from bson import ObjectId
from datetime import datetime

from models import Bill, BillCreate, BillUpdate, BillStatus
from database import get_bills_collection, get_items_collection


def serialize_bill(bill: dict) -> dict:
    """將 bill 中的 ObjectId 轉換為字串"""
    if "_id" in bill and isinstance(bill["_id"], ObjectId):
        bill["_id"] = str(bill["_id"])
    return bill


class BillService:
    """帳單服務"""

    @staticmethod
    async def create_bill(bill_data: BillCreate, creator_id: str) -> dict:
        """建立新帳單"""
        collection = get_bills_collection()

        bill = Bill(
            title=bill_data.title,
            description=bill_data.description,
            creator_id=creator_id,
            participants=bill_data.participants or [creator_id],
            guild_id=bill_data.guild_id,
            channel_id=bill_data.channel_id,
        )

        result = await collection.insert_one(
            bill.model_dump(by_alias=True, exclude={"id"}, mode="python")
        )
        created_bill = await collection.find_one({"_id": result.inserted_id})
        return serialize_bill(created_bill) if created_bill else None

    @staticmethod
    async def get_bill(bill_id: str) -> Optional[dict]:
        """取得單一帳單"""
        collection = get_bills_collection()
        bill = await collection.find_one({"_id": ObjectId(bill_id)})
        return serialize_bill(bill) if bill else None

    @staticmethod
    async def get_bill_with_items(bill_id: str) -> Optional[dict]:
        """取得帳單及其項目"""
        bill = await BillService.get_bill(bill_id)
        if not bill:
            return None

        # 取得該帳單的所有項目
        items_collection = get_items_collection()
        # 同時查詢 ObjectId 和字串格式的 bill_id
        items = await items_collection.find(
            {"$or": [{"bill_id": ObjectId(bill_id)}, {"bill_id": bill_id}]}
        ).to_list(None)

        # 將 items 中的 ObjectId 轉換為字串
        for item in items:
            if "_id" in item and isinstance(item["_id"], ObjectId):
                item["_id"] = str(item["_id"])
            if "bill_id" in item and isinstance(item["bill_id"], ObjectId):
                item["bill_id"] = str(item["bill_id"])

        bill["items"] = items
        return bill

    @staticmethod
    async def list_bills(
        user_id: Optional[str] = None,
        status: Optional[BillStatus] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> List[dict]:
        """列出帳單"""
        collection = get_bills_collection()

        query = {}
        if user_id:
            # 使用者是建立者或參與者
            query["$or"] = [
                {"creator_id": user_id},
                {"participants": user_id},
            ]
        if status:
            query["status"] = status

        bills = await collection.find(query).skip(skip).limit(limit).to_list(None)
        return [serialize_bill(bill) for bill in bills]

    @staticmethod
    async def update_bill(bill_id: str, bill_data: BillUpdate) -> Optional[dict]:
        """更新帳單"""
        collection = get_bills_collection()

        update_data = bill_data.model_dump(exclude_unset=True, mode="python")
        if not update_data:
            return await BillService.get_bill(bill_id)

        update_data["updated_at"] = datetime.now()

        await collection.update_one({"_id": ObjectId(bill_id)}, {"$set": update_data})

        return await BillService.get_bill(bill_id)

    @staticmethod
    async def delete_bill(bill_id: str) -> bool:
        """刪除帳單"""
        collection = get_bills_collection()
        items_collection = get_items_collection()

        # 同時刪除所有相關項目
        await items_collection.delete_many({"bill_id": ObjectId(bill_id)})

        result = await collection.delete_one({"_id": ObjectId(bill_id)})
        return result.deleted_count > 0

    @staticmethod
    async def add_participant(bill_id: str, user_id: str) -> Optional[dict]:
        """新增參與者"""
        collection = get_bills_collection()

        await collection.update_one(
            {"_id": ObjectId(bill_id)},
            {
                "$addToSet": {"participants": user_id},
                "$set": {"updated_at": datetime.now()},
            },
        )

        return await BillService.get_bill(bill_id)

    @staticmethod
    async def remove_participant(bill_id: str, user_id: str) -> Optional[dict]:
        """移除參與者"""
        collection = get_bills_collection()

        await collection.update_one(
            {"_id": ObjectId(bill_id)},
            {
                "$pull": {"participants": user_id},
                "$set": {"updated_at": datetime.now()},
            },
        )

        return await BillService.get_bill(bill_id)

    @staticmethod
    async def recalculate_total(bill_id: str) -> Optional[dict]:
        """重新計算帳單總金額"""
        import logging

        logger = logging.getLogger(__name__)

        items_collection = get_items_collection()
        bills_collection = get_bills_collection()

        # 計算所有項目的總金額
        # 同時查詢 ObjectId 和字串格式的 bill_id
        pipeline = [
            {"$match": {"$or": [{"bill_id": ObjectId(bill_id)}, {"bill_id": bill_id}]}},
            {"$group": {"_id": None, "total": {"$sum": "$amount"}}},
        ]

        # PyMongo async aggregate: await 後才能疊代
        cursor = await items_collection.aggregate(pipeline)
        result = []
        async for doc in cursor:
            result.append(doc)
            break  # 只需要第一個結果

        total = result[0]["total"] if result else 0

        logger.info(f"Recalculating total for bill {bill_id}: {total}")

        # 更新帳單總金額
        update_result = await bills_collection.update_one(
            {"_id": ObjectId(bill_id)},
            {"$set": {"total_amount": total, "updated_at": datetime.now()}},
        )

        logger.info(
            f"Update result: matched={update_result.matched_count}, "
            f"modified={update_result.modified_count}"
        )

        return await BillService.get_bill(bill_id)
