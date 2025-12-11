from fastapi import APIRouter, HTTPException, status
from bson import ObjectId, errors as bson_errors

from models import Settlement
from services.settlement_service import SettlementService
from services.bill_service import BillService

router = APIRouter(tags=["settlements"])


@router.post(
    "/bills/{bill_id}/settlements",
    response_model=Settlement,
    status_code=status.HTTP_201_CREATED,
)
async def create_settlement(bill_id: str):
    """為帳單建立結算（計算餘額和優化轉帳方案）"""
    try:
        ObjectId(bill_id)
    except (bson_errors.InvalidId, TypeError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="無效的帳單 ID 格式"
        )

    bill = await BillService.get_bill(bill_id)
    if not bill:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="找不到指定的帳單"
        )

    if bill.get("status") == "settled":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="帳單已結算，無法重複結算"
        )

    try:
        settlement = await SettlementService.create_settlement(bill_id)
        return settlement
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"建立結算失敗: {str(e)}",
        )


@router.get("/settlements/{settlement_id}", response_model=Settlement)
async def get_settlement(settlement_id: str):
    """取得結算詳情"""
    try:
        ObjectId(settlement_id)
    except (bson_errors.InvalidId, TypeError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="無效的結算 ID 格式"
        )

    settlement = await SettlementService.get_settlement(settlement_id)
    if not settlement:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="找不到指定的結算記錄"
        )

    return settlement


@router.get("/bills/{bill_id}/settlements", response_model=Settlement)
async def get_bill_settlement(bill_id: str):
    """取得帳單的結算記錄"""
    try:
        ObjectId(bill_id)
    except (bson_errors.InvalidId, TypeError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="無效的帳單 ID 格式"
        )

    settlement = await SettlementService.get_settlement_by_bill(bill_id)
    if not settlement:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="找不到該帳單的結算記錄"
        )

    return settlement
