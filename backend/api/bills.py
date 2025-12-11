from typing import List, Optional
from fastapi import APIRouter, HTTPException, status, Depends
from bson import ObjectId, errors as bson_errors

from models import BillCreate, BillUpdate, BillResponse, BillDetailResponse
from models.user import User
from services.bill_service import BillService
from services.discord_service import DiscordService
from api.auth import get_current_user

router = APIRouter(prefix="/bills", tags=["bills"])


@router.post("/", response_model=BillResponse, status_code=status.HTTP_201_CREATED)
async def create_bill(bill: BillCreate, current_user: User = Depends(get_current_user)):
    """建立新帳單"""
    try:
        created_bill = await BillService.create_bill(bill, current_user.discord_id)
        return created_bill
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"建立帳單失敗: {str(e)}",
        )


@router.get("/{bill_id}", response_model=BillDetailResponse)
async def get_bill(bill_id: str):
    """取得帳單詳情（包含項目列表）"""
    try:
        ObjectId(bill_id)
    except (bson_errors.InvalidId, TypeError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="無效的帳單 ID 格式"
        )

    bill = await BillService.get_bill_with_items(bill_id)
    if not bill:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="找不到指定的帳單"
        )

    return bill


@router.get("/", response_model=List[BillResponse])
async def list_bills(user_id: Optional[str] = None, skip: int = 0, limit: int = 100):
    """列出帳單（支援分頁和使用者過濾）"""
    try:
        bills = await BillService.list_bills(user_id=user_id, skip=skip, limit=limit)
        return bills
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"查詢帳單失敗: {str(e)}",
        )


@router.put("/{bill_id}", response_model=BillResponse)
async def update_bill(bill_id: str, bill_update: BillUpdate):
    """更新帳單資訊"""
    try:
        ObjectId(bill_id)
    except (bson_errors.InvalidId, TypeError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="無效的帳單 ID 格式"
        )

    updated_bill = await BillService.update_bill(bill_id, bill_update)
    if not updated_bill:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="找不到指定的帳單"
        )

    return updated_bill


@router.delete("/{bill_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_bill(bill_id: str):
    """刪除帳單（及其所有項目）"""
    try:
        ObjectId(bill_id)
    except (bson_errors.InvalidId, TypeError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="無效的帳單 ID 格式"
        )

    success = await BillService.delete_bill(bill_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="找不到指定的帳單"
        )


@router.post("/{bill_id}/participants", response_model=BillResponse)
async def add_participant(bill_id: str, user_data: dict):
    """添加參與者到帳單"""
    try:
        ObjectId(bill_id)
    except (bson_errors.InvalidId, TypeError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="無效的帳單 ID 格式"
        )

    user_id = user_data.get("user_id")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="缺少 user_id 參數"
        )

    # 先取得帳單資訊以獲取 guild_id
    bill = await BillService.get_bill(bill_id)
    if not bill:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="找不到指定的帳單"
        )

    # 驗證使用者是否為該 Guild 的成員
    guild_id = bill.get("guild_id")
    if guild_id:
        try:
            guild_members = await DiscordService.get_guild_members(guild_id)
            member_ids = {member["discord_id"] for member in guild_members}

            if user_id not in member_ids:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="該使用者不是此 Discord 伺服器的成員",
                )
        except Exception as e:
            if isinstance(e, HTTPException):
                raise
            # Discord API 錯誤,記錄但允許繼續
            import logging

            logging.warning(f"無法驗證 guild member: {e}. 允許新增參與者.")

    updated_bill = await BillService.add_participant(bill_id, user_id)
    if not updated_bill:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="找不到指定的帳單"
        )

    return updated_bill


@router.delete("/{bill_id}/participants/{user_id}", response_model=BillResponse)
async def remove_participant(bill_id: str, user_id: str):
    """從帳單移除參與者"""
    try:
        ObjectId(bill_id)
    except (bson_errors.InvalidId, TypeError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="無效的帳單 ID 格式"
        )

    updated_bill = await BillService.remove_participant(bill_id, user_id)
    if not updated_bill:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="找不到指定的帳單或參與者不存在",
        )

    return updated_bill
