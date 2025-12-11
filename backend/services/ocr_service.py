import os
import re
import time
import asyncio
import logging
from typing import List, Optional, Tuple

from models.ocr import OCREngine, OCRItem, OCRResult, TextBlock

logger = logging.getLogger(__name__)

# OCR 設定
CONFIDENCE_THRESHOLD = float(os.getenv("OCR_CONFIDENCE_THRESHOLD", "0.6"))
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

# 全域 Semaphore 限制並發
_ocr_semaphore = asyncio.Semaphore(3)

# 延遲初始化的 OCR 實例
_paddleocr_reader = None
_gemini_model = None


def get_paddleocr_reader():
    """延遲初始化 PaddleOCR Reader"""
    global _paddleocr_reader
    if _paddleocr_reader is None:
        try:
            from paddleocr import PaddleOCR

            _paddleocr_reader = PaddleOCR(
                use_angle_cls=True,
                lang="chinese_cht",
                use_gpu=False,
                show_log=False,
            )
            logger.info("PaddleOCR initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize PaddleOCR: {e}")
            raise
    return _paddleocr_reader


def get_gemini_model():
    """延遲初始化 Gemini Model"""
    global _gemini_model
    if _gemini_model is None:
        if not GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY not configured")
        try:
            import google.generativeai as genai

            genai.configure(api_key=GEMINI_API_KEY)
            _gemini_model = genai.GenerativeModel("gemini-1.5-flash")
            logger.info("Gemini model initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize Gemini: {e}")
            raise
    return _gemini_model


# 金額匹配模式
AMOUNT_PATTERNS = [
    r"\$\s*(\d+(?:,\d{3})*(?:\.\d{1,2})?)",  # $123.45, $1,234
    r"NT\$?\s*(\d+(?:,\d{3})*(?:\.\d{1,2})?)",  # NT$123, NT123
    r"(\d+(?:,\d{3})*(?:\.\d{1,2})?)\s*元",  # 123元, 1,234元
    r"(\d+(?:,\d{3})*)\.\d{2}(?!\d)",  # 123.00 (小數點格式)
    r"(?<!\d)(\d{2,6})(?!\d|\.|\,)",  # 獨立數字 (2-6位,避免日期等)
]


def extract_amount(text: str) -> Optional[int]:
    """
    從文字中提取金額並轉換為分

    Returns:
        int: 金額(分為單位), None if not found
    """
    for pattern in AMOUNT_PATTERNS:
        match = re.search(pattern, text)
        if match:
            amount_str = match.group(1).replace(",", "")
            try:
                amount_float = float(amount_str)
                # 轉換為分 (整數)
                return int(round(amount_float * 100))
            except ValueError:
                continue
    return None


def extract_item_name(text: str) -> str:
    """
    從文字中提取項目名稱 (去除金額和特殊字元)
    """
    # 移除金額
    for pattern in AMOUNT_PATTERNS:
        text = re.sub(pattern, "", text)

    # 移除常見標記
    text = re.sub(r"[*#@$]", "", text)

    # 移除數量標記 (如 x2, ×3)
    text = re.sub(r"[x×]\s*\d+", "", text, flags=re.IGNORECASE)

    # 移除 NT$, $ 等貨幣符號
    text = re.sub(r"NT\$?|\$", "", text, flags=re.IGNORECASE)

    # 清理空白
    text = text.strip()

    return text


def parse_text_to_amount(text: str) -> Optional[int]:
    """嘗試將純數字文字解析為金額"""
    cleaned = text.strip().replace(",", "")
    # 檢查是否為純數字或帶小數點
    if re.match(r"^\d+(\.\d{1,2})?$", cleaned):
        try:
            return int(round(float(cleaned) * 100))
        except ValueError:
            pass
    return None


class OCRService:
    """OCR 服務主類別"""

    @staticmethod
    async def process_receipt(image_path: str) -> OCRResult:
        """
        處理收據圖片的主要函數

        使用並發限制確保不會過載 CPU
        """
        async with _ocr_semaphore:
            return await OCRService._process_receipt_internal(image_path)

    @staticmethod
    async def _process_receipt_internal(image_path: str) -> OCRResult:
        """內部處理邏輯"""
        start_time = time.time()

        # 先嘗試 PaddleOCR
        try:
            text_blocks = await OCRService.extract_text_paddleocr(image_path)
            avg_confidence = OCRService.calculate_confidence(text_blocks)

            if avg_confidence >= CONFIDENCE_THRESHOLD and len(text_blocks) > 0:
                items = OCRService.parse_receipt_items(text_blocks)
                processing_time = time.time() - start_time

                return OCRResult(
                    items=items,
                    total_amount=sum(item.amount for item in items),
                    engine_used=OCREngine.PADDLEOCR,
                    processing_time=round(processing_time, 2),
                )
            else:
                logger.info(
                    f"PaddleOCR confidence too low ({avg_confidence:.2f}), "
                    "falling back to Gemini"
                )
        except Exception as e:
            logger.warning(f"PaddleOCR failed: {e}, falling back to Gemini")

        # Fallback 到 Gemini
        try:
            items = await OCRService.extract_items_gemini(image_path)
            processing_time = time.time() - start_time

            return OCRResult(
                items=items,
                total_amount=sum(item.amount for item in items),
                engine_used=OCREngine.GEMINI,
                processing_time=round(processing_time, 2),
            )
        except Exception as e:
            logger.error(f"Gemini also failed: {e}")
            raise ValueError("辨識失敗,請重試或手動輸入") from e

    @staticmethod
    async def extract_text_paddleocr(image_path: str) -> List[TextBlock]:
        """使用 PaddleOCR 提取文字"""
        loop = asyncio.get_event_loop()
        reader = get_paddleocr_reader()

        # 在線程池中執行 CPU 密集操作
        result = await loop.run_in_executor(
            None, lambda: reader.ocr(image_path, cls=True)
        )

        text_blocks = []
        if result and result[0]:
            for line in result[0]:
                box, (text, confidence) = line
                text_blocks.append(
                    TextBlock(
                        text=text,
                        confidence=confidence,
                        position=box,
                    )
                )

        return text_blocks

    @staticmethod
    async def extract_items_gemini(image_path: str) -> List[OCRItem]:
        """使用 Gemini Vision API 提取項目"""
        import PIL.Image

        model = get_gemini_model()
        image = PIL.Image.open(image_path)

        prompt = """
請辨識這張收據圖片,提取所有項目名稱和金額。

要求:
1. 只提取項目名稱和對應金額
2. 忽略總計、稅金、店家資訊、日期等
3. 金額統一為數字 (單位:元)
4. 以 JSON 格式返回

格式範例:
{
  "items": [
    {"name": "咖啡", "amount": 120},
    {"name": "三明治", "amount": 85}
  ]
}

只返回 JSON,不要其他說明文字。
"""
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(
            None, lambda: model.generate_content([prompt, image])
        )

        # 解析回應
        import json

        try:
            # 嘗試從回應中提取 JSON
            response_text = response.text.strip()
            # 移除可能的 markdown 代碼區塊標記
            if response_text.startswith("```"):
                response_text = re.sub(r"^```(?:json)?\n?", "", response_text)
                response_text = re.sub(r"\n?```$", "", response_text)

            data = json.loads(response_text)
            items = []
            for item_data in data.get("items", []):
                name = item_data.get("name", "").strip()
                amount = item_data.get("amount", 0)
                if name and amount > 0:
                    items.append(
                        OCRItem(
                            name=name,
                            amount=int(amount * 100),  # 轉換為分
                            confidence=0.8,  # Gemini 預設信心度
                        )
                    )
            return items
        except (json.JSONDecodeError, KeyError, TypeError) as e:
            logger.error(f"Failed to parse Gemini response: {e}")
            raise ValueError("無法解析辨識結果") from e

    @staticmethod
    def parse_receipt_items(text_blocks: List[TextBlock]) -> List[OCRItem]:
        """解析文字區塊為項目和金額"""
        if not text_blocks:
            return []

        # 按 Y 座標排序 (從上到下)
        sorted_blocks = sorted(
            text_blocks, key=lambda b: b.position[0][1] if b.position else 0
        )

        # 將區塊分組為行 (Y 座標相近)
        lines = OCRService._group_blocks_to_lines(sorted_blocks)

        items = []
        for line_blocks in lines:
            # 合併同行文字
            line_text = " ".join(b.text for b in line_blocks)
            avg_confidence = (
                sum(b.confidence for b in line_blocks) / len(line_blocks)
                if line_blocks
                else 0
            )

            # 嘗試提取金額
            amount = extract_amount(line_text)
            if amount is not None and amount > 0:
                # 提取項目名稱
                name = extract_item_name(line_text)
                if name and len(name) >= 1:
                    items.append(
                        OCRItem(
                            name=name,
                            amount=amount,
                            confidence=round(avg_confidence, 2),
                        )
                    )

        # 過濾掉可能是總計的項目 (通常金額很大且包含特定關鍵字)
        items = OCRService._filter_total_items(items)

        return items

    @staticmethod
    def _group_blocks_to_lines(
        blocks: List[TextBlock], tolerance: int = 30
    ) -> List[List[TextBlock]]:
        """將文字區塊按 Y 座標分組為行"""
        if not blocks:
            return []

        lines = []
        current_line = [blocks[0]]
        last_y = blocks[0].position[0][1] if blocks[0].position else 0

        for block in blocks[1:]:
            y = block.position[0][1] if block.position else 0
            if abs(y - last_y) < tolerance:
                current_line.append(block)
            else:
                lines.append(current_line)
                current_line = [block]
                last_y = y

        if current_line:
            lines.append(current_line)

        return lines

    @staticmethod
    def _filter_total_items(items: List[OCRItem]) -> List[OCRItem]:
        """過濾掉可能是總計的項目"""
        total_keywords = ["總計", "合計", "小計", "total", "sum", "subtotal"]

        filtered = []
        for item in items:
            name_lower = item.name.lower()
            if not any(kw in name_lower for kw in total_keywords):
                filtered.append(item)

        return filtered

    @staticmethod
    def calculate_confidence(text_blocks: List[TextBlock]) -> float:
        """計算整體辨識信心度"""
        if not text_blocks:
            return 0.0
        return sum(b.confidence for b in text_blocks) / len(text_blocks)
