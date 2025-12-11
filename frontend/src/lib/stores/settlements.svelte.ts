import { getSettlement, createSettlement } from '$lib/api/settlements';
import type { Settlement } from '$lib/types';

let currentSettlement = $state<Settlement | null>(null);
let isLoading = $state(false);
let error = $state<string>('');

/**
 * 載入帳單的結算資訊
 */
export async function loadSettlement(billId: string) {
	isLoading = true;
	error = '';
	try {
		currentSettlement = await getSettlement(billId);
	} catch (err) {
		error = err instanceof Error ? err.message : '載入結算資訊失敗';
		throw err;
	} finally {
		isLoading = false;
	}
}

/**
 * 建立新結算
 */
export async function addSettlement(billId: string): Promise<Settlement> {
	isLoading = true;
	error = '';
	try {
		const settlement = await createSettlement(billId);
		currentSettlement = settlement;
		return settlement;
	} catch (err) {
		error = err instanceof Error ? err.message : '建立結算失敗';
		throw err;
	} finally {
		isLoading = false;
	}
}

/**
 * 清除當前結算
 */
export function clearSettlement() {
	currentSettlement = null;
	error = '';
}

export function getCurrentSettlement() {
	return currentSettlement;
}

export function getIsLoading() {
	return isLoading;
}

export function getError() {
	return error;
}
