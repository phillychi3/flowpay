from typing import List, Optional
from bson import ObjectId
from datetime import datetime

from models import Item, ItemCreate, ItemUpdate
from database import get_items_collection
from services.bill_service import BillService


def serialize_item(item: dict) -> dict:
    """將 item 中的 ObjectId 轉換為字串"""
    if "_id" in item and isinstance(item["_id"], ObjectId):
        item["_id"] = str(item["_id"])
    if "bill_id" in item and isinstance(item["bill_id"], ObjectId):
        item["bill_id"] = str(item["bill_id"])
    return item


class ItemService:
    """項目服務"""

    @staticmethod
    async def create_item(bill_id: str, item_data: ItemCreate) -> dict:
        """建立新項目"""
        collection = get_items_collection()

        item = Item(
            bill_id=ObjectId(bill_id),
            name=item_data.name,
            amount=item_data.amount,
            payer_id=item_data.payer_id,
            split_method=item_data.split_method,
            participants=item_data.participants,
            description=item_data.description,
        )

        # 使用 mode='python' 來保留 ObjectId 類型
        item_dict = item.model_dump(by_alias=True, exclude={"id"}, mode="python")

        result = await collection.insert_one(item_dict)
        created_item = await collection.find_one({"_id": result.inserted_id})

        # 更新帳單總金額
        await BillService.recalculate_total(bill_id)

        return serialize_item(created_item) if created_item else None

    @staticmethod
    async def get_item(item_id: str) -> Optional[dict]:
        """取得單一項目"""
        collection = get_items_collection()
        item = await collection.find_one({"_id": ObjectId(item_id)})
        return serialize_item(item) if item else None

    @staticmethod
    async def list_items_by_bill(bill_id: str) -> List[dict]:
        """列出帳單的所有項目"""
        collection = get_items_collection()
        # 同時查詢 ObjectId 和字串格式的 bill_id
        items = await collection.find(
            {"$or": [{"bill_id": ObjectId(bill_id)}, {"bill_id": bill_id}]}
        ).to_list(None)
        return [serialize_item(item) for item in items]

    @staticmethod
    async def update_item(item_id: str, item_data: ItemUpdate) -> Optional[dict]:
        """更新項目"""
        collection = get_items_collection()

        # 取得原項目以獲取 bill_id
        original_item = await ItemService.get_item(item_id)
        if not original_item:
            return None

        update_data = item_data.model_dump(exclude_unset=True, mode="python")
        if not update_data:
            return original_item

        update_data["updated_at"] = datetime.now()

        await collection.update_one({"_id": ObjectId(item_id)}, {"$set": update_data})

        # 更新帳單總金額
        bill_id = str(original_item["bill_id"])
        await BillService.recalculate_total(bill_id)

        return await ItemService.get_item(item_id)

    @staticmethod
    async def delete_item(item_id: str) -> bool:
        """刪除項目"""
        collection = get_items_collection()

        # 取得項目以獲取 bill_id
        item = await ItemService.get_item(item_id)
        if not item:
            return False

        result = await collection.delete_one({"_id": ObjectId(item_id)})

        if result.deleted_count > 0:
            # 更新帳單總金額
            bill_id = str(item["bill_id"])
            await BillService.recalculate_total(bill_id)
            return True

        return False
