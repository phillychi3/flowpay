import { apiGet, apiPost } from './client';
import type { Settlement } from '$lib/types';

/**
 * 取得帳單的結算資訊
 */
export async function getSettlement(billId: string): Promise<Settlement> {
	return apiGet<Settlement>(`/bills/${billId}/settlements`);
}

/**
 * 建立新結算
 */
export async function createSettlement(billId: string): Promise<Settlement> {
	return apiPost<Settlement>(`/bills/${billId}/settlements`);
}
