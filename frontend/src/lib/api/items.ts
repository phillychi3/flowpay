import { apiGet, apiPost, apiPut, apiDelete } from './client';
import type { Item, ItemCreate, ItemUpdate } from '$lib/types';

/**
 * 取得帳單的項目列表
 */
export async function getItems(billId: string): Promise<Item[]> {
	return apiGet<Item[]>(`/bills/${billId}/items`);
}

/**
 * 取得單一項目
 */
export async function getItem(billId: string, itemId: string): Promise<Item> {
	return apiGet<Item>(`/bills/${billId}/items/${itemId}`);
}

/**
 * 建立新項目
 */
export async function createItem(billId: string, data: ItemCreate): Promise<Item> {
	return apiPost<Item>(`/bills/${billId}/items`, data);
}

/**
 * 更新項目
 */
export async function updateItem(billId: string, itemId: string, data: ItemUpdate): Promise<Item> {
	return apiPut<Item>(`/bills/${billId}/items/${itemId}`, data);
}

/**
 * 刪除項目
 */
export async function deleteItem(billId: string, itemId: string): Promise<void> {
	return apiDelete<void>(`/bills/${billId}/items/${itemId}`);
}
