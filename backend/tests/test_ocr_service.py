"""
OCRService 單元測試
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from services.ocr_service import (
    OCRService,
    extract_amount,
    extract_item_name,
    CONFIDENCE_THRESHOLD,
)
from models.ocr import OCREngine, OCRItem, OCRResult, TextBlock


class TestExtractAmount:
    """金額提取測試"""

    def test_dollar_sign(self):
        """測試 $ 格式"""
        assert extract_amount("$123") == 12300
        assert extract_amount("$ 456.78") == 45678
        assert extract_amount("$1,234.56") == 123456

    def test_nt_dollar(self):
        """測試 NT$ 格式"""
        assert extract_amount("NT$100") == 10000
        assert extract_amount("NT$ 250") == 25000
        assert extract_amount("NT$1,500") == 150000

    def test_yuan_suffix(self):
        """測試 元 格式"""
        assert extract_amount("85元") == 8500
        assert extract_amount("1,200元") == 120000
        assert extract_amount("100.50元") == 10050

    def test_decimal_format(self):
        """測試小數點格式"""
        assert extract_amount("120.00") == 12000
        assert extract_amount("50.50") == 5050

    def test_no_amount(self):
        """測試無金額"""
        assert extract_amount("咖啡") is None
        assert extract_amount("") is None

    def test_mixed_text(self):
        """測試混合文字"""
        assert extract_amount("咖啡 $120") == 12000
        assert extract_amount("午餐套餐 NT$350") == 35000


class TestExtractItemName:
    """項目名稱提取測試"""

    def test_remove_amount(self):
        """測試移除金額"""
        assert extract_item_name("咖啡 $120") == "咖啡"
        assert extract_item_name("午餐 NT$350") == "午餐"
        assert extract_item_name("飲料 85元") == "飲料"

    def test_remove_special_chars(self):
        """測試移除特殊字元"""
        assert extract_item_name("*咖啡") == "咖啡"
        assert extract_item_name("#套餐") == "套餐"

    def test_remove_quantity(self):
        """測試移除數量"""
        assert extract_item_name("咖啡 x2 $240") == "咖啡"
        assert extract_item_name("紅茶 ×3") == "紅茶"

    def test_empty_result(self):
        """測試空結果"""
        assert extract_item_name("$100") == ""
        assert extract_item_name("") == ""


class TestOCRServiceParseItems:
    """OCRService.parse_receipt_items 測試"""

    def test_empty_blocks(self):
        """測試空區塊列表"""
        result = OCRService.parse_receipt_items([])
        assert result == []

    def test_single_item(self):
        """測試單一項目"""
        blocks = [
            TextBlock(
                text="咖啡 $120",
                confidence=0.95,
                position=[[0, 0], [100, 0], [100, 20], [0, 20]],
            )
        ]
        result = OCRService.parse_receipt_items(blocks)
        assert len(result) == 1
        assert result[0].name == "咖啡"
        assert result[0].amount == 12000

    def test_multiple_items(self):
        """測試多項目"""
        blocks = [
            TextBlock(
                text="咖啡 $120",
                confidence=0.95,
                position=[[0, 0], [100, 0], [100, 20], [0, 20]],
            ),
            TextBlock(
                text="三明治 $85",
                confidence=0.90,
                position=[[0, 30], [100, 30], [100, 50], [0, 50]],
            ),
        ]
        result = OCRService.parse_receipt_items(blocks)
        assert len(result) == 2
        assert result[0].name == "咖啡"
        assert result[1].name == "三明治"

    def test_filter_total(self):
        """測試過濾總計"""
        blocks = [
            TextBlock(
                text="咖啡 $120",
                confidence=0.95,
                position=[[0, 0], [100, 0], [100, 20], [0, 20]],
            ),
            TextBlock(
                text="總計 $120",
                confidence=0.95,
                position=[[0, 30], [100, 30], [100, 50], [0, 50]],
            ),
        ]
        result = OCRService.parse_receipt_items(blocks)
        assert len(result) == 1
        assert result[0].name == "咖啡"


class TestOCRServiceCalculateConfidence:
    """OCRService.calculate_confidence 測試"""

    def test_empty_blocks(self):
        """測試空區塊"""
        result = OCRService.calculate_confidence([])
        assert result == 0.0

    def test_single_block(self):
        """測試單一區塊"""
        blocks = [
            TextBlock(
                text="test",
                confidence=0.8,
                position=[[0, 0], [10, 0], [10, 10], [0, 10]],
            )
        ]
        result = OCRService.calculate_confidence(blocks)
        assert result == 0.8

    def test_multiple_blocks(self):
        """測試多區塊平均"""
        blocks = [
            TextBlock(
                text="test1",
                confidence=0.8,
                position=[[0, 0], [10, 0], [10, 10], [0, 10]],
            ),
            TextBlock(
                text="test2",
                confidence=0.6,
                position=[[0, 20], [10, 20], [10, 30], [0, 30]],
            ),
        ]
        result = OCRService.calculate_confidence(blocks)
        assert result == 0.7


@pytest.mark.asyncio
class TestOCRServiceProcessReceipt:
    """OCRService.process_receipt 整合測試"""

    async def test_paddleocr_success(self, mocker):
        """測試 PaddleOCR 成功情況"""
        mock_blocks = [
            TextBlock(
                text="咖啡 $120",
                confidence=0.95,
                position=[[0, 0], [100, 0], [100, 20], [0, 20]],
            )
        ]

        mocker.patch.object(
            OCRService,
            "extract_text_paddleocr",
            return_value=mock_blocks,
        )

        result = await OCRService.process_receipt("/test/image.jpg")

        assert result.engine_used == OCREngine.PADDLEOCR
        assert len(result.items) == 1
        assert result.items[0].name == "咖啡"
        assert result.processing_time >= 0

    async def test_fallback_to_gemini(self, mocker):
        """測試 Fallback 到 Gemini"""
        # PaddleOCR 返回低信心度
        low_confidence_blocks = [
            TextBlock(
                text="???",
                confidence=0.3,
                position=[[0, 0], [10, 0], [10, 10], [0, 10]],
            )
        ]

        mocker.patch.object(
            OCRService,
            "extract_text_paddleocr",
            return_value=low_confidence_blocks,
        )

        mock_gemini_items = [OCRItem(name="咖啡", amount=12000, confidence=0.8)]
        mocker.patch.object(
            OCRService,
            "extract_items_gemini",
            return_value=mock_gemini_items,
        )

        result = await OCRService.process_receipt("/test/image.jpg")

        assert result.engine_used == OCREngine.GEMINI
        assert len(result.items) == 1
        assert result.items[0].name == "咖啡"

    async def test_paddleocr_error_fallback(self, mocker):
        """測試 PaddleOCR 錯誤時 Fallback"""
        mocker.patch.object(
            OCRService,
            "extract_text_paddleocr",
            side_effect=Exception("PaddleOCR Error"),
        )

        mock_gemini_items = [OCRItem(name="咖啡", amount=12000, confidence=0.8)]
        mocker.patch.object(
            OCRService,
            "extract_items_gemini",
            return_value=mock_gemini_items,
        )

        result = await OCRService.process_receipt("/test/image.jpg")

        assert result.engine_used == OCREngine.GEMINI

    async def test_both_engines_fail(self, mocker):
        """測試兩個引擎都失敗"""
        mocker.patch.object(
            OCRService,
            "extract_text_paddleocr",
            side_effect=Exception("PaddleOCR Error"),
        )

        mocker.patch.object(
            OCRService,
            "extract_items_gemini",
            side_effect=Exception("Gemini Error"),
        )

        with pytest.raises(ValueError, match="辨識失敗"):
            await OCRService.process_receipt("/test/image.jpg")


class TestGroupBlocksToLines:
    """_group_blocks_to_lines 測試"""

    def test_empty_blocks(self):
        """測試空區塊"""
        result = OCRService._group_blocks_to_lines([])
        assert result == []

    def test_single_block(self):
        """測試單一區塊"""
        blocks = [
            TextBlock(
                text="test",
                confidence=0.9,
                position=[[0, 0], [10, 0], [10, 10], [0, 10]],
            )
        ]
        result = OCRService._group_blocks_to_lines(blocks)
        assert len(result) == 1
        assert len(result[0]) == 1

    def test_same_line_blocks(self):
        """測試同行區塊"""
        blocks = [
            TextBlock(
                text="item",
                confidence=0.9,
                position=[[0, 0], [50, 0], [50, 20], [0, 20]],
            ),
            TextBlock(
                text="$100",
                confidence=0.9,
                position=[[60, 0], [100, 0], [100, 20], [60, 20]],
            ),
        ]
        result = OCRService._group_blocks_to_lines(blocks)
        assert len(result) == 1
        assert len(result[0]) == 2

    def test_multiple_lines(self):
        """測試多行區塊"""
        blocks = [
            TextBlock(
                text="line1",
                confidence=0.9,
                position=[[0, 0], [50, 0], [50, 20], [0, 20]],
            ),
            TextBlock(
                text="line2",
                confidence=0.9,
                position=[[0, 50], [50, 50], [50, 70], [0, 70]],
            ),
        ]
        result = OCRService._group_blocks_to_lines(blocks)
        assert len(result) == 2
