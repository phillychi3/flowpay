import { apiGet, apiPost, apiPut, apiDelete } from './client';
import type { Bill, BillCreate, BillUpdate, BillDetail } from '$lib/types';

/**
 * 取得帳單列表
 */
export async function getBills(params?: {
	guild_id?: string;
	status?: 'open' | 'settled';
	skip?: number;
	limit?: number;
}): Promise<Bill[]> {
	return apiGet<Bill[]>('/bills', params);
}

/**
 * 取得單一帳單詳情
 */
export async function getBill(billId: string): Promise<BillDetail> {
	return apiGet<BillDetail>(`/bills/${billId}`);
}

/**
 * 建立新帳單
 */
export async function createBill(data: BillCreate): Promise<Bill> {
	return apiPost<Bill>('/bills', data);
}

/**
 * 更新帳單
 */
export async function updateBill(billId: string, data: BillUpdate): Promise<Bill> {
	return apiPut<Bill>(`/bills/${billId}`, data);
}

/**
 * 刪除帳單
 */
export async function deleteBill(billId: string): Promise<void> {
	return apiDelete<void>(`/bills/${billId}`);
}

/**
 * 新增參與者到帳單
 */
export async function addParticipant(billId: string, userId: string): Promise<Bill> {
	return apiPost<Bill>(`/bills/${billId}/participants`, { user_id: userId });
}

/**
 * 從帳單移除參與者
 */
export async function removeParticipant(billId: string, userId: string): Promise<Bill> {
	return apiDelete<Bill>(`/bills/${billId}/participants/${userId}`);
}
