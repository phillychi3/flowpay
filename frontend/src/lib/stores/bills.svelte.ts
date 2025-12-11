import { getBills, getBill, createBill, updateBill, deleteBill } from '$lib/api/bills';
import type { Bill, BillDetail, BillCreate, BillUpdate } from '$lib/types';

let bills = $state<Bill[]>([]);
let currentBill = $state<BillDetail | null>(null);
let isLoading = $state(false);
let error = $state<string>('');

/**
 * 載入帳單列表
 */
export async function loadBills(params?: {
	guild_id?: string;
	status?: 'open' | 'settled';
	skip?: number;
	limit?: number;
}) {
	isLoading = true;
	error = '';
	try {
		bills = await getBills(params);
	} catch (err) {
		error = err instanceof Error ? err.message : '載入帳單列表失敗';
		throw err;
	} finally {
		isLoading = false;
	}
}

/**
 * 載入單一帳單詳情
 */
export async function loadBill(billId: string) {
	isLoading = true;
	error = '';
	try {
		currentBill = await getBill(billId);
	} catch (err) {
		error = err instanceof Error ? err.message : '載入帳單詳情失敗';
		throw err;
	} finally {
		isLoading = false;
	}
}

/**
 * 建立新帳單
 */
export async function addBill(data: BillCreate): Promise<Bill> {
	isLoading = true;
	error = '';
	try {
		const newBill = await createBill(data);
		bills = [newBill, ...bills];
		return newBill;
	} catch (err) {
		error = err instanceof Error ? err.message : '建立帳單失敗';
		throw err;
	} finally {
		isLoading = false;
	}
}

/**
 * 更新帳單
 */
export async function modifyBill(billId: string, data: BillUpdate): Promise<Bill> {
	isLoading = true;
	error = '';
	try {
		const updatedBill = await updateBill(billId, data);

		// 更新列表中的帳單
		bills = bills.map((b) => (b._id === billId ? updatedBill : b));

		// 如果是當前帳單,也更新它
		if (currentBill && currentBill._id === billId) {
			currentBill = { ...currentBill, ...updatedBill };
		}

		return updatedBill;
	} catch (err) {
		error = err instanceof Error ? err.message : '更新帳單失敗';
		throw err;
	} finally {
		isLoading = false;
	}
}

/**
 * 刪除帳單
 */
export async function removeBill(billId: string) {
	isLoading = true;
	error = '';
	try {
		await deleteBill(billId);
		bills = bills.filter((b) => b._id !== billId);

		if (currentBill && currentBill._id === billId) {
			currentBill = null;
		}
	} catch (err) {
		error = err instanceof Error ? err.message : '刪除帳單失敗';
		throw err;
	} finally {
		isLoading = false;
	}
}

/**
 * 清除當前帳單
 */
export function clearCurrentBill() {
	currentBill = null;
}

/**
 * 清除所有狀態
 */
export function clearBills() {
	bills = [];
	currentBill = null;
	error = '';
}

// Getters
export function getBillsList() {
	return bills;
}

export function getCurrentBill() {
	return currentBill;
}

export function getIsLoading() {
	return isLoading;
}

export function getError() {
	return error;
}
