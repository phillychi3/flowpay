from typing import List
from fastapi import APIRouter, HTTPException, status
from bson import ObjectId, errors as bson_errors

from models import ItemCreate, ItemUpdate, Item
from services.item_service import ItemService

router = APIRouter(tags=["items"])


@router.post(
    "/bills/{bill_id}/items", response_model=Item, status_code=status.HTTP_201_CREATED
)
async def create_item(bill_id: str, item: ItemCreate):
    """建立新項目（自動更新帳單總金額）"""
    try:
        ObjectId(bill_id)
    except (bson_errors.InvalidId, TypeError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="無效的帳單 ID 格式"
        )

    try:
        created_item = await ItemService.create_item(bill_id, item)
        return created_item
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"建立項目失敗: {str(e)}",
        )


@router.get("/items/{item_id}", response_model=Item)
async def get_item(item_id: str):
    """取得項目詳情"""
    try:
        ObjectId(item_id)
    except (bson_errors.InvalidId, TypeError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="無效的項目 ID 格式"
        )

    item = await ItemService.get_item(item_id)
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="找不到指定的項目"
        )

    return item


@router.get("/bills/{bill_id}/items", response_model=List[Item])
async def list_bill_items(bill_id: str):
    """列出帳單的所有項目"""
    try:
        ObjectId(bill_id)
    except (bson_errors.InvalidId, TypeError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="無效的帳單 ID 格式"
        )

    try:
        items = await ItemService.list_items_by_bill(bill_id)
        return items
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"查詢項目失敗: {str(e)}",
        )


@router.put("/bills/{bill_id}/items/{item_id}", response_model=Item)
async def update_item(bill_id: str, item_id: str, item_update: ItemUpdate):
    """更新項目（自動重新計算帳單總金額）"""
    try:
        ObjectId(bill_id)
        ObjectId(item_id)
    except (bson_errors.InvalidId, TypeError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="無效的 ID 格式"
        )

    updated_item = await ItemService.update_item(item_id, item_update)
    if not updated_item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="找不到指定的項目"
        )

    return updated_item


@router.delete(
    "/bills/{bill_id}/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT
)
async def delete_item(bill_id: str, item_id: str):
    """刪除項目（自動更新帳單總金額）"""
    try:
        ObjectId(bill_id)
        ObjectId(item_id)
    except (bson_errors.InvalidId, TypeError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="無效的 ID 格式"
        )

    success = await ItemService.delete_item(item_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="找不到指定的項目"
        )
