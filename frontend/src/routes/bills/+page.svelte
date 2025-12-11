<script lang="ts">
	import { onMount } from 'svelte';
	import { goto } from '$app/navigation';
	import { isAuthenticated } from '$lib/stores/auth.svelte';
	import { loadBills, getBillsList } from '$lib/stores/bills.svelte';
	import { loadGuilds, getGuilds } from '$lib/stores/guilds.svelte';
	import { LoadingSpinner } from '$lib/components';
	import type { Bill, Guild, BillStatus } from '$lib/types';

	let bills = $state<Bill[]>([]);
	let guilds = $state<Guild[]>([]);
	let isLoading = $state(false);
	let error = $state('');

	let selectedGuildId = $state<string>('');
	let selectedStatus = $state<BillStatus | ''>('');
	let currentPage = $state(0);
	const pageSize = 20;

	const hasMore = $derived(bills.length === pageSize);

	onMount(async () => {
		if (!isAuthenticated()) {
			goto('/login');
			return;
		}

		await loadData();
	});

	async function loadData() {
		isLoading = true;
		error = '';
		try {
			await loadGuilds().catch(() => {
				// Guilds 載入失敗不影響帳單顯示
			});
			guilds = getGuilds();

			await loadBills({
				skip: currentPage * pageSize,
				limit: pageSize,
				...(selectedGuildId && { guild_id: selectedGuildId }),
				...(selectedStatus && { status: selectedStatus })
			});
			bills = getBillsList();
		} catch (err) {
			error = err instanceof Error ? err.message : '載入帳單失敗';
		} finally {
			isLoading = false;
		}
	}

	async function handleFilterChange() {
		currentPage = 0;
		await loadData();
	}

	async function handleNextPage() {
		currentPage++;
		await loadData();
	}

	async function handlePrevPage() {
		if (currentPage > 0) {
			currentPage--;
			await loadData();
		}
	}

	function formatDate(dateString: string): string {
		const date = new Date(dateString);
		return date.toLocaleDateString('zh-TW', {
			year: 'numeric',
			month: '2-digit',
			day: '2-digit'
		});
	}

	function formatAmount(amount: number): string {
		return (amount / 100).toFixed(2);
	}
</script>

<div class="container mx-auto p-4 md:p-8">
	<!-- Header -->
	<div class="mb-8 flex items-center justify-between">
		<div>
			<h1 class="h1">帳單列表</h1>
			<p class="text-surface-600 dark:text-surface-300">管理您的所有分帳</p>
		</div>
		<a href="/bills/new" class="btn flex items-center gap-2 preset-filled-primary-500">
			<svg class="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
				<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4" />
			</svg>
			建立帳單
		</a>
	</div>

	<!-- Filters -->
	<div class="mb-6 card preset-outlined-surface-200-800 p-6">
		<div class="grid grid-cols-1 gap-4 md:grid-cols-3">
			<!-- Guild Filter -->
			{#if guilds.length > 0}
				<div>
					<label for="guild-filter" class="label mb-2">
						<span>Discord 伺服器</span>
					</label>
					<select
						id="guild-filter"
						class="select"
						bind:value={selectedGuildId}
						onchange={handleFilterChange}
					>
						<option value="">所有伺服器</option>
						{#each guilds as guild}
							<option value={guild.id}>{guild.name}</option>
						{/each}
					</select>
				</div>
			{/if}

			<!-- Status Filter -->
			<div>
				<label for="status-filter" class="label mb-2">
					<span>狀態</span>
				</label>
				<select
					id="status-filter"
					class="select"
					bind:value={selectedStatus}
					onchange={handleFilterChange}
				>
					<option value="">全部</option>
					<option value="open">進行中</option>
					<option value="settled">已結算</option>
				</select>
			</div>
		</div>
	</div>

	<!-- Loading State -->
	{#if isLoading && bills.length === 0}
		<div class="flex h-64 items-center justify-center">
			<LoadingSpinner size="lg" message="載入帳單列表中..." />
		</div>
	{:else}
		<!-- Bills Grid -->
		<div class="space-y-6">
			{#if bills.length === 0}
				<div
					class="block divide-y overflow-hidden card preset-outlined-surface-500 p-12 text-center"
				>
					<svg
						class="mx-auto mb-4 h-20 w-20 text-surface-400"
						fill="none"
						stroke="currentColor"
						viewBox="0 0 24 24"
					>
						<path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
						/>
					</svg>
					<h3 class="mb-2 h3">尚無帳單</h3>
					<p class="mb-6 text-surface-600 dark:text-surface-300">開始建立您的第一個分帳吧!</p>
					<a href="/bills/new" class="btn preset-filled-primary-500">建立帳單</a>
				</div>
			{:else}
				{#each bills as bill}
					<a
						href="/bills/{bill._id}"
						class="block divide-y overflow-hidden card preset-outlined-surface-500 transition-colors hover:preset-tonal-surface"
					>
						<div class="p-6">
							<div class="mb-4 flex flex-col items-start justify-between gap-4 sm:flex-row">
								<div class="min-w-0 flex-1">
									<div class="mb-2 flex flex-wrap items-center gap-3">
										<h3 class="truncate h3">{bill.title}</h3>
										<span
											class="badge {bill.status === 'open'
												? 'preset-filled-success-500'
												: 'preset-filled-surface-500'}"
										>
											{bill.status === 'open' ? '進行中' : '已結算'}
										</span>
									</div>
									{#if bill.description}
										<p class="mb-3 text-surface-600 dark:text-surface-300">{bill.description}</p>
									{/if}
								</div>
								<div class="shrink-0 text-center sm:text-right">
									<p class="mb-1 text-sm text-surface-500">總金額</p>
									<p class="text-3xl font-bold">
										${formatAmount(bill.total_amount)}
									</p>
								</div>
							</div>

							<div
								class="flex flex-wrap items-center gap-4 text-sm text-surface-600 sm:gap-6 dark:text-surface-300"
							>
								<div class="flex items-center gap-2">
									<svg class="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
										<path
											stroke-linecap="round"
											stroke-linejoin="round"
											stroke-width="2"
											d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z"
										/>
									</svg>
									<span>{formatDate(bill.created_at)}</span>
								</div>

								<div class="flex items-center gap-2">
									<svg class="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
										<path
											stroke-linecap="round"
											stroke-linejoin="round"
											stroke-width="2"
											d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z"
										/>
									</svg>
									<span>{bill.participants.length} 位參與者</span>
								</div>

								{#if bill.guild_id}
									<div class="flex items-center gap-2">
										<svg class="h-5 w-5 fill-current" viewBox="0 0 24 24">
											<path
												d="M20.317 4.37a19.791 19.791 0 0 0-4.885-1.515a.074.074 0 0 0-.079.037c-.21.375-.444.864-.608 1.25a18.27 18.27 0 0 0-5.487 0a12.64 12.64 0 0 0-.617-1.25a.077.077 0 0 0-.079-.037A19.736 19.736 0 0 0 3.677 4.37a.07.07 0 0 0-.032.027C.533 9.046-.32 13.58.099 18.057a.082.082 0 0 0 .031.057a19.9 19.9 0 0 0 5.993 3.03a.078.078 0 0 0 .084-.028a14.09 14.09 0 0 0 1.226-1.994a.076.076 0 0 0-.041-.106a13.107 13.107 0 0 1-1.872-.892a.077.077 0 0 1-.008-.128a10.2 10.2 0 0 0 .372-.292a.074.074 0 0 1 .077-.01c3.928 1.793 8.18 1.793 12.062 0a.074.074 0 0 1 .078.01c.12.098.246.198.373.292a.077.077 0 0 1-.006.127a12.299 12.299 0 0 1-1.873.892a.077.077 0 0 0-.041.107c.36.698.772 1.362 1.225 1.993a.076.076 0 0 0 .084.028a19.839 19.839 0 0 0 6.002-3.03a.077.077 0 0 0 .032-.054c.5-5.177-.838-9.674-3.549-13.66a.061.061 0 0 0-.031-.03zM8.02 15.33c-1.183 0-2.157-1.085-2.157-2.419c0-1.333.956-2.419 2.157-2.419c1.21 0 2.176 1.096 2.157 2.42c0 1.333-.956 2.418-2.157 2.418zm7.975 0c-1.183 0-2.157-1.085-2.157-2.419c0-1.333.955-2.419 2.157-2.419c1.21 0 2.176 1.096 2.157 2.42c0 1.333-.946 2.418-2.157 2.418z"
											/>
										</svg>
										<span>Discord Server</span>
									</div>
								{/if}
							</div>
						</div>
					</a>
				{/each}
			{/if}
		</div>

		<!-- Pagination -->
		{#if bills.length > 0}
			<div class="mt-6 flex items-center justify-between">
				<button
					onclick={handlePrevPage}
					disabled={currentPage === 0 || isLoading}
					class="btn preset-tonal-surface disabled:opacity-50"
				>
					上一頁
				</button>

				<span class="text-surface-600 dark:text-surface-300">第 {currentPage + 1} 頁</span>

				<button
					onclick={handleNextPage}
					disabled={!hasMore || isLoading}
					class="btn preset-tonal-surface disabled:opacity-50"
				>
					下一頁
				</button>
			</div>
		{/if}
	{/if}

	<!-- Error Message -->
	{#if error}
		<aside class="alert mt-4 preset-filled-error-500">
			<svg class="h-6 w-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
				<path
					stroke-linecap="round"
					stroke-linejoin="round"
					stroke-width="2"
					d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
				/>
			</svg>
			<div class="alert-message">
				<p>{error}</p>
			</div>
		</aside>
	{/if}
</div>
