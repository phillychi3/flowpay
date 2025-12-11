from pydantic import BaseModel, Field
from typing import List, Literal
from enum import Enum


class OCREngine(str, Enum):
    """OCR 引擎類型"""

    PADDLEOCR = "paddleocr"
    GEMINI = "gemini"


class OCRItem(BaseModel):
    """辨識的單一項目"""

    model_config = {
        "json_schema_extra": {
            "example": {"name": "咖啡", "amount": 12000, "confidence": 0.95}
        }
    }

    name: str = Field(..., description="項目名稱", min_length=1, max_length=200)
    amount: int = Field(..., description="金額(分為單位)", ge=0)
    confidence: float = Field(..., description="辨識信心度 (0.0-1.0)", ge=0.0, le=1.0)


class OCRResult(BaseModel):
    """完整 OCR 辨識結果"""

    model_config = {
        "json_schema_extra": {
            "example": {
                "items": [
                    {"name": "咖啡", "amount": 12000, "confidence": 0.95},
                    {"name": "三明治", "amount": 8500, "confidence": 0.88},
                ],
                "total_amount": 20500,
                "engine_used": "paddleocr",
                "processing_time": 3.5,
            }
        }
    }

    items: List[OCRItem] = Field(default_factory=list, description="辨識到的項目列表")
    total_amount: int = Field(default=0, description="總金額(分為單位)")
    engine_used: OCREngine = Field(..., description="使用的 OCR 引擎")
    processing_time: float = Field(..., description="處理時間(秒)")


class TextBlock(BaseModel):
    """OCR 文字區塊"""

    text: str = Field(..., description="辨識的文字")
    confidence: float = Field(..., description="信心度", ge=0.0, le=1.0)
    position: List[List[float]] = Field(
        default_factory=list,
        description="文字區塊位置 [[x1,y1], [x2,y2], [x3,y3], [x4,y4]]",
    )


class OCRPreviewRequest(BaseModel):
    """OCR 預覽請求 (用於 API 文件)"""

    pass  # 圖片通過 multipart/form-data 上傳


class OCRPreviewResponse(OCRResult):
    """OCR 預覽回應"""

    pass


class BillOCRRequest(BaseModel):
    """帳單 OCR 請求參數"""

    auto_add: bool = Field(default=False, description="是否自動添加項目到帳單")
