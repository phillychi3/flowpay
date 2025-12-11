<script lang="ts">
	import { onMount } from 'svelte';
	import { goto } from '$app/navigation';
	import { page } from '$app/stores';
	import { isAuthenticated } from '$lib/stores/auth.svelte';
	import { loadBill, getCurrentBill } from '$lib/stores/bills.svelte';
	import { LoadingSpinner, ErrorAlert } from '$lib/components';
	import { apiClient } from '$lib/api';
	import type { BillDetail, Settlement } from '$lib/types';

	let billId = $state('');
	let bill = $state<BillDetail | null>(null);
	let settlement = $state<Settlement | null>(null);
	let isLoading = $state(false);
	let isCreating = $state(false);
	let error = $state('');

	onMount(async () => {
		if (!isAuthenticated()) {
			goto('/login?redirect=/bills/' + $page.params.id + '/settlement');
			return;
		}

		const id = $page.params.id;
		if (!id) {
			error = '無效的帳單 ID';
			return;
		}
		billId = id;

		await loadData();
	});

	async function loadData() {
		isLoading = true;
		error = '';
		try {
			await loadBill(billId);
			bill = getCurrentBill();

			if (!bill) {
				error = '找不到此帳單';
				return;
			}

			await loadSettlement();
		} catch (err) {
			if (err instanceof Error) {
				error = err.message;
			} else {
				error = '載入失敗';
			}
		} finally {
			isLoading = false;
		}
	}

	async function loadSettlement() {
		try {
			settlement = await apiClient.getSettlement(billId);
		} catch (err) {
			if (err instanceof Error && err.message.includes('404')) {
				settlement = null;
			} else {
				console.error('載入結算資料失敗:', err);
			}
		}
	}

	async function handleCreateSettlement() {
		if (!bill) return;

		if (bill.items.length === 0) {
			error = '帳單沒有任何項目,無法建立結算';
			return;
		}

		if (!confirm('確定要建立結算嗎?建立後帳單將無法再新增或修改項目。')) {
			return;
		}

		isCreating = true;
		error = '';

		try {
			settlement = await apiClient.createSettlement(billId);

			await loadBill(billId);
			bill = getCurrentBill();
		} catch (err) {
			if (err instanceof Error) {
				error = err.message;
			} else {
				error = '建立結算失敗';
			}
		} finally {
			isCreating = false;
		}
	}

	function handleBack() {
		goto(`/bills/${billId}`);
	}

	function formatAmount(amount: number): string {
		return (amount / 100).toFixed(2);
	}

	function formatDate(dateString: string): string {
		const date = new Date(dateString);
		return date.toLocaleDateString('zh-TW', {
			year: 'numeric',
			month: '2-digit',
			day: '2-digit',
			hour: '2-digit',
			minute: '2-digit'
		});
	}
</script>

<div class="container mx-auto max-w-6xl p-4 md:p-8">
	<!-- Loading State -->
	{#if isLoading && !bill}
		<div class="flex h-64 items-center justify-center">
			<LoadingSpinner size="lg" message="載入中..." />
		</div>
	{:else if error && !bill}
		<!-- Error State -->
		<div class="space-y-6">
			<ErrorAlert title="載入失敗" message={error} />
			<div class="flex justify-center">
				<button onclick={handleBack} class="btn preset-filled-primary-500">返回帳單</button>
			</div>
		</div>
	{:else if bill}
		<!-- Header -->
		<div class="mb-8">
			<div class="mb-4 flex items-center gap-3">
				<button onclick={handleBack} class="btn-icon preset-tonal-surface" aria-label="返回帳單">
					<svg class="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M10 19l-7-7m0 0l7-7m-7 7h18"
						/>
					</svg>
				</button>
				<div>
					<h1 class="h1">結算資訊</h1>
					<p class="text-surface-600 dark:text-surface-300">{bill.title}</p>
				</div>
			</div>

			<!-- Bill Summary -->
			<div class="card preset-outlined-surface-200-800 p-4">
				<div class="flex items-center justify-between">
					<div>
						<p class="text-sm text-surface-600 dark:text-surface-300">總金額</p>
						<p class="text-2xl font-bold text-primary-500">${formatAmount(bill.total_amount)}</p>
					</div>
					<div>
						<p class="text-sm text-surface-600 dark:text-surface-300">項目數量</p>
						<p class="text-xl font-medium">{bill.items.length} 項</p>
					</div>
					<div>
						<p class="text-sm text-surface-600 dark:text-surface-300">參與者</p>
						<p class="text-xl font-medium">{bill.participants.length} 人</p>
					</div>
				</div>
			</div>
		</div>

		<!-- Error Alert -->
		{#if error}
			<div class="mb-6">
				<ErrorAlert title="錯誤" message={error} />
			</div>
		{/if}

		<!-- Settlement Content -->
		{#if settlement}
			<!-- Balances Table -->
			<div class="mb-6 card preset-outlined-surface-200-800">
				<header class="border-b border-surface-200 p-4 dark:border-surface-800">
					<h2 class="h2">參與者餘額</h2>
					<p class="mt-1 text-sm text-surface-600 dark:text-surface-300">
						正數表示應收,負數表示應付
					</p>
				</header>

				<div class="p-4">
					<div class="overflow-x-auto">
						<table class="table-hover table w-full">
							<thead>
								<tr class="border-b border-surface-200 dark:border-surface-800">
									<th class="p-3 text-left">參與者</th>
									<th class="p-3 text-right">餘額</th>
									<th class="p-3 text-center">狀態</th>
								</tr>
							</thead>
							<tbody>
								{#each settlement.balances as balance}
									{@const amount = balance.balance / 100}
									{@const isPositive = amount > 0}
									{@const isZero = amount === 0}
									<tr class="border-b border-surface-200 dark:border-surface-800">
										<td class="p-3">
											<div class="flex min-w-0 items-center gap-3">
												<div
													class="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-primary-500 font-bold text-white"
												>
													{balance.user_id.charAt(0).toUpperCase()}
												</div>
												<span class="truncate font-medium">{balance.user_id}</span>
											</div>
										</td>
										<td class="p-3 text-right">
											<span
												class="text-lg font-bold {isPositive
													? 'text-success-500'
													: isZero
														? 'text-surface-500'
														: 'text-error-500'}"
											>
												${amount > 0 ? '+' : ''}{amount.toFixed(2)}
											</span>
										</td>
										<td class="p-3 text-center">
											{#if isZero}
												<span class="badge preset-filled-surface-500">已結清</span>
											{:else if isPositive}
												<span class="badge preset-filled-success-500">應收</span>
											{:else}
												<span class="badge preset-filled-error-500">應付</span>
											{/if}
										</td>
									</tr>
								{/each}
							</tbody>
						</table>
					</div>
				</div>
			</div>

			<!-- Transactions List -->
			<div class="card preset-outlined-surface-200-800">
				<header class="border-b border-surface-200 p-4 dark:border-surface-800">
					<h2 class="h2">轉帳方案</h2>
					<p class="mt-1 text-sm text-surface-600 dark:text-surface-300">
						按照以下方案轉帳即可完成結算
					</p>
				</header>

				<div class="p-4">
					{#if settlement.transactions.length === 0}
						<div class="py-8 text-center text-surface-500">
							<svg
								class="mx-auto mb-4 h-16 w-16"
								fill="none"
								stroke="currentColor"
								viewBox="0 0 24 24"
							>
								<path
									stroke-linecap="round"
									stroke-linejoin="round"
									stroke-width="2"
									d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"
								/>
							</svg>
							<p class="font-medium">所有參與者已結清,無需轉帳</p>
						</div>
					{:else}
						<div class="space-y-4">
							{#each settlement.transactions as transaction, index}
								<div
									class="preset-filled-surface-50-900 flex flex-col items-center gap-4 card p-4 transition-all hover:ring-2 hover:ring-primary-500 sm:flex-row"
								>
									<!-- Step Number -->
									<div
										class="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-primary-500 font-bold text-white"
									>
										{index + 1}
									</div>

									<!-- Transaction Details -->
									<div class="flex w-full flex-1 flex-col items-center gap-4 sm:flex-row">
										<!-- From User -->
										<div class="flex min-w-0 flex-1 items-center gap-2">
											<div
												class="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-error-500 text-sm font-bold text-white"
											>
												{transaction.from_user_id.charAt(0).toUpperCase()}
											</div>
											<span class="truncate font-medium">{transaction.from_user_id}</span>
										</div>

										<!-- Arrow -->
										<div
											class="flex shrink-0 items-center gap-2 text-surface-600 dark:text-surface-300"
										>
											<svg
												class="h-6 w-6 rotate-90 sm:rotate-0"
												fill="none"
												stroke="currentColor"
												viewBox="0 0 24 24"
											>
												<path
													stroke-linecap="round"
													stroke-linejoin="round"
													stroke-width="2"
													d="M17 8l4 4m0 0l-4 4m4-4H3"
												/>
											</svg>
										</div>

										<!-- To User -->
										<div class="flex min-w-0 flex-1 items-center gap-2">
											<div
												class="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-success-500 text-sm font-bold text-white"
											>
												{transaction.to_user_id.charAt(0).toUpperCase()}
											</div>
											<span class="truncate font-medium">{transaction.to_user_id}</span>
										</div>
									</div>

									<!-- Amount -->
									<div class="shrink-0 text-center sm:text-right">
										<p class="text-2xl font-bold text-primary-500">
											${formatAmount(transaction.amount)}
										</p>
									</div>
								</div>
							{/each}
						</div>
					{/if}
				</div>
			</div>

			<!-- Settlement Info -->
			{#if settlement.created_at}
				<div class="mt-6 text-center text-sm text-surface-600 dark:text-surface-300">
					結算建立時間: {formatDate(settlement.created_at)}
				</div>
			{/if}
		{:else if bill.status === 'open'}
			<!-- Create Settlement -->
			<div class="card preset-outlined-surface-200-800 p-8">
				<div class="space-y-6 text-center">
					<div
						class="mx-auto flex h-20 w-20 items-center justify-center rounded-full bg-primary-100 dark:bg-primary-900/30"
					>
						<svg
							class="h-10 w-10 text-primary-500"
							fill="none"
							stroke="currentColor"
							viewBox="0 0 24 24"
						>
							<path
								stroke-linecap="round"
								stroke-linejoin="round"
								stroke-width="2"
								d="M9 7h6m0 10v-3m-3 3h.01M9 17h.01M9 14h.01M12 14h.01M15 11h.01M12 11h.01M9 11h.01M7 21h10a2 2 0 002-2V5a2 2 0 00-2-2H7a2 2 0 00-2 2v14a2 2 0 002 2z"
							/>
						</svg>
					</div>

					<div>
						<h2 class="mb-2 h2">尚未建立結算</h2>
						<p class="text-surface-600 dark:text-surface-300">
							點擊下方按鈕建立結算,系統將自動計算每位參與者的餘額和最優轉帳方案
						</p>
					</div>

					{#if bill.items.length === 0}
						<div class="alert preset-tonal-warning">
							<p>帳單目前沒有任何項目,請先新增項目後再建立結算</p>
						</div>
						<button onclick={handleBack} class="btn preset-filled-primary-500">
							返回帳單新增項目
						</button>
					{:else}
						<button
							onclick={handleCreateSettlement}
							class="btn preset-filled-success-500"
							disabled={isCreating}
						>
							{#if isCreating}
								<LoadingSpinner size="sm" />
								<span>建立中...</span>
							{:else}
								<svg class="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
									<path
										stroke-linecap="round"
										stroke-linejoin="round"
										stroke-width="2"
										d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"
									/>
								</svg>
								建立結算
							{/if}
						</button>
					{/if}
				</div>
			</div>
		{/if}

		<!-- Back Button -->
		<div class="mt-6 flex justify-center">
			<button onclick={handleBack} class="btn preset-tonal-surface">返回帳單</button>
		</div>
	{/if}
</div>
