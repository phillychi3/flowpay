import os
import tempfile
import aiofiles
from typing import Annotated, Optional

from fastapi import APIRouter, HTTPException, UploadFile, File, status
from fastapi.responses import JSONResponse

from models.ocr import OCRResult, OCRPreviewResponse, BillOCRRequest
from services.ocr_service import OCRService

router = APIRouter(tags=["ocr"])


MAX_FILE_SIZE = int(os.getenv("OCR_MAX_FILE_SIZE", str(10 * 1024 * 1024)))  # 10MB
TEMP_DIR = os.getenv("OCR_TEMP_DIR", tempfile.gettempdir() + "/ocr_uploads")
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


os.makedirs(TEMP_DIR, exist_ok=True)


def validate_file(file: UploadFile) -> None:
    """驗證上傳檔案"""

    filename = file.filename or ""
    ext = os.path.splitext(filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"不支援的檔案格式。支援格式: {', '.join(ALLOWED_EXTENSIONS)}",
        )


@router.post("/ocr/preview", response_model=OCRPreviewResponse)
async def ocr_preview(file: Annotated[UploadFile, File(...)]):
    """
    上傳收據圖片進行 OCR 辨識預覽

    - 上傳收據圖片
    - 返回辨識結果供用戶確認
    - 不會建立任何帳單或項目
    """
    validate_file(file)

    temp_path = None
    try:
        content = await file.read()

        if len(content) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"檔案過大。最大限制: {MAX_FILE_SIZE // 1024 // 1024}MB",
            )

        ext = os.path.splitext(file.filename or ".jpg")[1]
        temp_path = os.path.join(TEMP_DIR, f"ocr_{os.urandom(8).hex()}{ext}")

        async with aiofiles.open(temp_path, "wb") as f:
            await f.write(content)

        result = await OCRService.process_receipt(temp_path)

        return result

    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e),
        ) from None
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"OCR 處理失敗: {str(e)}",
        ) from None
    finally:
        if temp_path and os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except OSError:
                pass


@router.post("/bills/{bill_id}/ocr", response_model=OCRResult)
async def bill_ocr_add_items(
    bill_id: str,
    file: Annotated[UploadFile, File(...)],
    payer_id: Optional[str] = None,
):
    """
    上傳收據圖片並將辨識結果新增至帳單

    - 上傳收據圖片
    - 執行 OCR 辨識
    - 將辨識的項目直接新增到指定帳單
    """
    from bson import ObjectId, errors as bson_errors
    from services.item_service import ItemService
    from models import ItemCreate, ItemParticipant, SplitMethod

    try:
        ObjectId(bill_id)
    except (bson_errors.InvalidId, TypeError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="無效的帳單 ID 格式",
        ) from None

    validate_file(file)

    temp_path = None
    try:
        content = await file.read()

        if len(content) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"檔案過大。最大限制: {MAX_FILE_SIZE // 1024 // 1024}MB",
            )

        ext = os.path.splitext(file.filename or ".jpg")[1]
        temp_path = os.path.join(TEMP_DIR, f"ocr_{os.urandom(8).hex()}{ext}")

        async with aiofiles.open(temp_path, "wb") as f:
            await f.write(content)

        result = await OCRService.process_receipt(temp_path)

        from services.bill_service import BillService

        bill = await BillService.get_bill(bill_id)
        if not bill:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="找不到指定的帳單",
            )

        actual_payer_id: str = payer_id or bill.get("creator_id", "")
        if not actual_payer_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="無法確定付款人，請提供 payer_id",
            )
        participants = bill.get("participants", [])

        for ocr_item in result.items:
            item_data = ItemCreate(
                name=ocr_item.name,
                amount=ocr_item.amount,
                payer_id=actual_payer_id,
                split_method=SplitMethod.EQUAL,
                participants=[
                    ItemParticipant(user_id=p, shares=1.0) for p in participants
                ],
                description=f"OCR 辨識 (信心度: {ocr_item.confidence:.0%})",
            )
            await ItemService.create_item(bill_id, item_data)

        return result

    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e),
        ) from None
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"OCR 處理失敗: {str(e)}",
        ) from None
    finally:
        if temp_path and os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except OSError:
                pass
