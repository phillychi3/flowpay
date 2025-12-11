const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1';

export interface OCRItem {
	name: string;
	amount: number;
	confidence: number;
}

export interface OCRResult {
	items: OCRItem[];
	total_amount: number;
	engine_used: 'paddleocr' | 'gemini';
	processing_time: number;
}

/**
 * 從 cookie 取得 JWT token
 */
function getAuthToken(): string | null {
	if (typeof window === 'undefined') return null;

	const cookieValue = document.cookie
		.split('; ')
		.find((row) => row.startsWith('auth_token='))
		?.split('=')[1];

	return cookieValue || null;
}

/**
 * OCR 預覽 - 上傳圖片進行辨識
 */
export async function ocrPreview(file: File): Promise<OCRResult> {
	const formData = new FormData();
	formData.append('file', file);

	const headers: Record<string, string> = {};
	const token = getAuthToken();
	if (token) {
		headers['Authorization'] = `Bearer ${token}`;
	}

	const response = await fetch(`${API_BASE_URL}/ocr/preview`, {
		method: 'POST',
		headers,
		body: formData
	});

	if (!response.ok) {
		const error = await response.json().catch(() => ({}));
		throw new Error(error.detail || `HTTP ${response.status}`);
	}

	return response.json();
}

/**
 * 帳單 OCR - 辨識並新增項目到帳單
 */
export async function billOCR(billId: string, file: File, payerId?: string): Promise<OCRResult> {
	const formData = new FormData();
	formData.append('file', file);
	if (payerId) {
		formData.append('payer_id', payerId);
	}

	const headers: Record<string, string> = {};
	const token = getAuthToken();
	if (token) {
		headers['Authorization'] = `Bearer ${token}`;
	}

	const response = await fetch(`${API_BASE_URL}/bills/${billId}/ocr`, {
		method: 'POST',
		headers,
		body: formData
	});

	if (!response.ok) {
		const error = await response.json().catch(() => ({}));
		throw new Error(error.detail || `HTTP ${response.status}`);
	}

	return response.json();
}
