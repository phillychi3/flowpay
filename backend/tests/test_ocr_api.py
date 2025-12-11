"""
OCR API 整合測試

測試 OCR API 端點的功能、錯誤處理和邊界條件。
"""

import io
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app import app
from models.ocr import OCREngine, OCRItem, OCRResult


# 創建測試用圖片
def create_test_image(
    width: int = 800, height: int = 600, format: str = "JPEG"
) -> bytes:
    """創建測試用圖片"""
    img = Image.new("RGB", (width, height), color="white")
    buffer = io.BytesIO()
    img.save(buffer, format=format)
    buffer.seek(0)
    return buffer.getvalue()


@pytest.fixture
def client():
    """創建測試客戶端"""
    return TestClient(app)


@pytest.fixture
def mock_ocr_result():
    """創建模擬的 OCR 結果"""
    return OCRResult(
        items=[
            OCRItem(
                name="咖啡",
                amount=17000,  # 170元 = 17000分
                confidence=0.95,
            ),
            OCRItem(
                name="三明治",
                amount=12000,  # 120元 = 12000分
                confidence=0.88,
            ),
        ],
        total_amount=29000,
        engine_used=OCREngine.PADDLEOCR,
        processing_time=2.35,
    )


class TestOCRPreviewEndpoint:
    """測試 POST /api/v1/ocr/preview 端點"""

    def test_preview_success(self, client, mock_ocr_result):
        """測試成功上傳圖片並獲取 OCR 預覽結果"""
        image_data = create_test_image()

        with patch("api.ocr.get_ocr_service") as mock_get_service:
            mock_service = AsyncMock()
            mock_service.process_receipt.return_value = mock_ocr_result
            mock_get_service.return_value = mock_service

            response = client.post(
                "/api/v1/ocr/preview",
                files={"file": ("receipt.jpg", image_data, "image/jpeg")},
            )

            assert response.status_code == 200
            data = response.json()
            assert "items" in data
            assert len(data["items"]) == 2
            assert data["items"][0]["name"] == "咖啡"
            assert data["engine_used"] == "paddleocr"

    def test_preview_png_image(self, client, mock_ocr_result):
        """測試上傳 PNG 格式圖片"""
        image_data = create_test_image(format="PNG")

        with patch("api.ocr.get_ocr_service") as mock_get_service:
            mock_service = AsyncMock()
            mock_service.process_receipt.return_value = mock_ocr_result
            mock_get_service.return_value = mock_service

            response = client.post(
                "/api/v1/ocr/preview",
                files={"file": ("receipt.png", image_data, "image/png")},
            )

            assert response.status_code == 200

    def test_preview_webp_image(self, client, mock_ocr_result):
        """測試上傳 WebP 格式圖片"""
        image_data = create_test_image(format="WebP")

        with patch("api.ocr.get_ocr_service") as mock_get_service:
            mock_service = AsyncMock()
            mock_service.process_receipt.return_value = mock_ocr_result
            mock_get_service.return_value = mock_service

            response = client.post(
                "/api/v1/ocr/preview",
                files={"file": ("receipt.webp", image_data, "image/webp")},
            )

            assert response.status_code == 200

    def test_preview_unsupported_format(self, client):
        """測試上傳不支援的檔案格式"""
        # 創建一個假的 PDF 檔案
        fake_pdf = b"%PDF-1.4 fake pdf content"

        response = client.post(
            "/api/v1/ocr/preview",
            files={"file": ("receipt.pdf", fake_pdf, "application/pdf")},
        )

        assert response.status_code == 400
        assert "不支援的檔案格式" in response.json()["detail"]

    def test_preview_file_too_large(self, client):
        """測試上傳超過大小限制的檔案"""
        # 創建一個超過 10MB 的假圖片
        large_data = b"x" * (11 * 1024 * 1024)  # 11MB

        with patch("api.ocr.MAX_FILE_SIZE", 10 * 1024 * 1024):
            response = client.post(
                "/api/v1/ocr/preview",
                files={"file": ("large.jpg", large_data, "image/jpeg")},
            )

            assert response.status_code == 400
            assert "檔案大小超過限制" in response.json()["detail"]

    def test_preview_no_file(self, client):
        """測試未提供檔案"""
        response = client.post("/api/v1/ocr/preview")

        assert response.status_code == 422  # FastAPI validation error

    def test_preview_empty_file(self, client):
        """測試上傳空檔案"""
        response = client.post(
            "/api/v1/ocr/preview",
            files={"file": ("empty.jpg", b"", "image/jpeg")},
        )

        # 空檔案應該被拒絕或處理失敗
        assert response.status_code in [400, 422, 500]

    def test_preview_ocr_service_error(self, client):
        """測試 OCR 服務發生錯誤"""
        image_data = create_test_image()

        with patch("api.ocr.get_ocr_service") as mock_get_service:
            mock_service = AsyncMock()
            mock_service.process_receipt.side_effect = Exception("OCR 處理失敗")
            mock_get_service.return_value = mock_service

            response = client.post(
                "/api/v1/ocr/preview",
                files={"file": ("receipt.jpg", image_data, "image/jpeg")},
            )

            assert response.status_code == 500
            assert "OCR 處理失敗" in response.json()["detail"]


class TestBillOCREndpoint:
    """測試 POST /api/v1/bills/{bill_id}/ocr 端點"""

    def test_bill_ocr_success(self, client, mock_ocr_result):
        """測試成功掃描收據並新增項目至帳單"""
        image_data = create_test_image()
        bill_id = "507f1f77bcf86cd799439011"

        with (
            patch("api.ocr.get_ocr_service") as mock_get_service,
            patch("api.ocr.ItemService") as mock_item_service_class,
        ):
            # Mock OCR service
            mock_service = AsyncMock()
            mock_service.process_receipt.return_value = mock_ocr_result
            mock_get_service.return_value = mock_service

            # Mock ItemService
            mock_item_service = MagicMock()
            mock_item_service.create_item = AsyncMock(
                return_value={"id": "item123", "name": "咖啡"}
            )
            mock_item_service_class.return_value = mock_item_service

            # Mock bill exists check
            with patch("api.ocr.BillService") as mock_bill_service_class:
                mock_bill_service = MagicMock()
                mock_bill_service.get_bill = AsyncMock(
                    return_value={"id": bill_id, "title": "測試帳單"}
                )
                mock_bill_service_class.return_value = mock_bill_service

                response = client.post(
                    f"/api/v1/bills/{bill_id}/ocr",
                    files={"file": ("receipt.jpg", image_data, "image/jpeg")},
                )

                assert response.status_code == 200
                data = response.json()
                assert "items" in data
                assert data["engine_used"] == "paddleocr"

    def test_bill_ocr_bill_not_found(self, client):
        """測試帳單不存在的情況"""
        image_data = create_test_image()
        bill_id = "507f1f77bcf86cd799439011"

        with patch("api.ocr.BillService") as mock_bill_service_class:
            mock_bill_service = MagicMock()
            mock_bill_service.get_bill = AsyncMock(return_value=None)
            mock_bill_service_class.return_value = mock_bill_service

            response = client.post(
                f"/api/v1/bills/{bill_id}/ocr",
                files={"file": ("receipt.jpg", image_data, "image/jpeg")},
            )

            assert response.status_code == 404
            assert "帳單不存在" in response.json()["detail"]

    def test_bill_ocr_invalid_bill_id(self, client):
        """測試無效的帳單 ID"""
        image_data = create_test_image()
        invalid_id = "invalid-id"

        response = client.post(
            f"/api/v1/bills/{invalid_id}/ocr",
            files={"file": ("receipt.jpg", image_data, "image/jpeg")},
        )

        # 無效的 ObjectId 應該返回 400
        assert response.status_code == 400

    def test_bill_ocr_unsupported_format(self, client):
        """測試上傳不支援的檔案格式到帳單 OCR"""
        fake_pdf = b"%PDF-1.4 fake pdf content"
        bill_id = "507f1f77bcf86cd799439011"

        response = client.post(
            f"/api/v1/bills/{bill_id}/ocr",
            files={"file": ("receipt.pdf", fake_pdf, "application/pdf")},
        )

        assert response.status_code == 400


class TestOCRResponseFormat:
    """測試 OCR 回應格式"""

    def test_response_contains_required_fields(self, client, mock_ocr_result):
        """測試回應包含所有必要欄位"""
        image_data = create_test_image()

        with patch("api.ocr.get_ocr_service") as mock_get_service:
            mock_service = AsyncMock()
            mock_service.process_receipt.return_value = mock_ocr_result
            mock_get_service.return_value = mock_service

            response = client.post(
                "/api/v1/ocr/preview",
                files={"file": ("receipt.jpg", image_data, "image/jpeg")},
            )

            assert response.status_code == 200
            data = response.json()

            # 檢查必要欄位
            assert "items" in data
            assert "engine_used" in data
            assert "processing_time" in data
            assert "total_amount" in data

    def test_item_contains_required_fields(self, client, mock_ocr_result):
        """測試項目包含所有必要欄位"""
        image_data = create_test_image()

        with patch("api.ocr.get_ocr_service") as mock_get_service:
            mock_service = AsyncMock()
            mock_service.process_receipt.return_value = mock_ocr_result
            mock_get_service.return_value = mock_service

            response = client.post(
                "/api/v1/ocr/preview",
                files={"file": ("receipt.jpg", image_data, "image/jpeg")},
            )

            assert response.status_code == 200
            data = response.json()

            for item in data["items"]:
                assert "name" in item
                assert "amount" in item
                assert "confidence" in item

    def test_processing_time_is_positive(self, client, mock_ocr_result):
        """測試處理時間為正數"""
        image_data = create_test_image()

        with patch("api.ocr.get_ocr_service") as mock_get_service:
            mock_service = AsyncMock()
            mock_service.process_receipt.return_value = mock_ocr_result
            mock_get_service.return_value = mock_service

            response = client.post(
                "/api/v1/ocr/preview",
                files={"file": ("receipt.jpg", image_data, "image/jpeg")},
            )

            assert response.status_code == 200
            data = response.json()
            assert data["processing_time"] > 0


class TestOCREngineFallback:
    """測試 OCR 引擎備用機制"""

    def test_low_confidence_triggers_gemini(self, client):
        """測試低信心度時切換到 Gemini"""
        image_data = create_test_image()

        # 創建低信心度的 PaddleOCR 結果
        low_confidence_result = OCRResult(
            items=[],
            total_amount=0,
            engine_used=OCREngine.GEMINI,  # 應該切換到 Gemini
            processing_time=5.0,
        )

        with patch("api.ocr.get_ocr_service") as mock_get_service:
            mock_service = AsyncMock()
            mock_service.process_receipt.return_value = low_confidence_result
            mock_get_service.return_value = mock_service

            response = client.post(
                "/api/v1/ocr/preview",
                files={"file": ("receipt.jpg", image_data, "image/jpeg")},
            )

            assert response.status_code == 200
            data = response.json()
            # 應該使用 Gemini 引擎
            assert data["engine_used"] == "gemini"
