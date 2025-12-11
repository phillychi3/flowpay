const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1';

/**
 * API 錯誤類別
 */
export class ApiError extends Error {
	constructor(
		message: string,
		public status: number,
		public data?: unknown
	) {
		super(message);
		this.name = 'ApiError';
	}
}

/**
 * 從 cookie 取得 JWT token
 */
function getAuthToken(): string | null {
	if (typeof window === 'undefined') return null;

	// 從 cookie 讀取 auth_token
	const cookieValue = document.cookie
		.split('; ')
		.find((row) => row.startsWith('auth_token='))
		?.split('=')[1];

	return cookieValue || null;
}

/**
 * 建立請求 headers
 */
function buildHeaders(customHeaders?: Record<string, string>): HeadersInit {
	const headers: Record<string, string> = {
		'Content-Type': 'application/json',
		...customHeaders
	};

	const token = getAuthToken();
	if (token) {
		headers['Authorization'] = `Bearer ${token}`;
	}

	return headers;
}

/**
 * 處理 API 回應
 */
async function handleResponse<T>(response: Response): Promise<T> {
	if (!response.ok) {
		let errorMessage = `HTTP ${response.status}: ${response.statusText}`;
		let errorData: unknown;

		try {
			errorData = await response.json();
			if (errorData && typeof errorData === 'object' && 'detail' in errorData) {
				errorMessage = String(errorData.detail);
			}
		} catch {
			// 無法解析 JSON,使用預設錯誤訊息
		}

		throw new ApiError(errorMessage, response.status, errorData);
	}

	// 處理 204 No Content
	if (response.status === 204) {
		return undefined as T;
	}

	return await response.json();
}

/**
 * GET 請求
 */
export async function apiGet<T>(
	endpoint: string,
	params?: Record<string, string | number | boolean>
): Promise<T> {
	const url = new URL(`${API_BASE_URL}${endpoint}`);

	if (params) {
		Object.entries(params).forEach(([key, value]) => {
			url.searchParams.append(key, String(value));
		});
	}

	const response = await fetch(url.toString(), {
		method: 'GET',
		headers: buildHeaders()
	});

	return handleResponse<T>(response);
}

/**
 * POST 請求
 */
export async function apiPost<T>(endpoint: string, data?: unknown): Promise<T> {
	const response = await fetch(`${API_BASE_URL}${endpoint}`, {
		method: 'POST',
		headers: buildHeaders(),
		body: data ? JSON.stringify(data) : undefined
	});

	return handleResponse<T>(response);
}

/**
 * PUT 請求
 */
export async function apiPut<T>(endpoint: string, data?: unknown): Promise<T> {
	const response = await fetch(`${API_BASE_URL}${endpoint}`, {
		method: 'PUT',
		headers: buildHeaders(),
		body: data ? JSON.stringify(data) : undefined
	});

	return handleResponse<T>(response);
}

/**
 * PATCH 請求
 */
export async function apiPatch<T>(endpoint: string, data?: unknown): Promise<T> {
	const response = await fetch(`${API_BASE_URL}${endpoint}`, {
		method: 'PATCH',
		headers: buildHeaders(),
		body: data ? JSON.stringify(data) : undefined
	});

	return handleResponse<T>(response);
}

/**
 * DELETE 請求
 */
export async function apiDelete<T>(endpoint: string): Promise<T> {
	const response = await fetch(`${API_BASE_URL}${endpoint}`, {
		method: 'DELETE',
		headers: buildHeaders()
	});

	return handleResponse<T>(response);
}
