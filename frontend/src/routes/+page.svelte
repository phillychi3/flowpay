<script lang="ts">
	import { onMount } from 'svelte';
	import { goto } from '$app/navigation';
	import { isAuthenticated, getCurrentUser } from '$lib/stores/auth.svelte';
	import { loadBills, getBillsList } from '$lib/stores/bills.svelte';
	import { loadGuilds, getGuilds } from '$lib/stores/guilds.svelte';
	import type { Bill, Guild } from '$lib/types';

	let bills = $state<Bill[]>([]);
	let guilds = $state<Guild[]>([]);
	let selectedGuildId = $state<string | null>(null);
	let isLoading = $state(false);
	let error = $state('');

	const stats = $derived({
		totalBills: bills.length,
		openBillsCount: bills.filter((b) => b.status === 'open').length,
		settledBillsCount: bills.filter((b) => b.status === 'settled').length
	});

	const recentBills = $derived(bills.slice(0, 5));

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
			await Promise.all([loadGuilds().catch(() => {}), loadBills({ limit: 10 })]);

			bills = getBillsList();
			guilds = getGuilds();
		} catch (err) {
			error = err instanceof Error ? err.message : '載入資料失敗';
		} finally {
			isLoading = false;
		}
	}

	async function handleGuildFilter(guildId: string | null) {
		selectedGuildId = guildId;
		isLoading = true;
		try {
			await loadBills(guildId ? { guild_id: guildId, limit: 10 } : { limit: 10 });
			bills = getBillsList();
		} catch (err) {
			error = err instanceof Error ? err.message : '載入帳單失敗';
		} finally {
			isLoading = false;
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

<div class="container mx-auto space-y-8 p-4 md:p-8">
	<!-- Header -->
	<div class="space-y-2">
		<h1 class="h1">儀表板</h1>
		<p class="text-surface-600 dark:text-surface-300">
			歡迎回來, {getCurrentUser()?.username || '使用者'}
		</p>
	</div>

	<!-- Loading State -->
	{#if isLoading && bills.length === 0}
		<div class="flex h-64 items-center justify-center">
			<div class="h-12 w-12 animate-spin rounded-full border-b-2 border-primary-500"></div>
		</div>
	{:else}
		<!-- Stats Cards -->
		<div class="grid grid-cols-1 gap-6 md:grid-cols-3">
			<!-- Total Bills -->
			<div class="card preset-outlined-surface-200-800 p-6">
				<div class="flex items-center justify-between">
					<div>
						<p class="mb-1 text-sm text-surface-600 dark:text-surface-300">總帳單數</p>
						<p class="text-3xl font-bold">{stats.totalBills}</p>
					</div>
					<div class="rounded-full bg-primary-500/10 p-3">
						<svg
							class="h-8 w-8 text-primary-500"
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
					</div>
				</div>
			</div>

			<!-- Open Bills -->
			<div class="card preset-outlined-surface-200-800 p-6">
				<div class="flex items-center justify-between">
					<div>
						<p class="mb-1 text-sm text-surface-600 dark:text-surface-300">進行中</p>
						<p class="text-3xl font-bold text-success-500">{stats.openBillsCount}</p>
					</div>
					<div class="rounded-full bg-success-500/10 p-3">
						<svg
							class="h-8 w-8 text-success-500"
							fill="none"
							stroke="currentColor"
							viewBox="0 0 24 24"
						>
							<path
								stroke-linecap="round"
								stroke-linejoin="round"
								stroke-width="2"
								d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"
							/>
						</svg>
					</div>
				</div>
			</div>

			<!-- Settled Bills -->
			<div class="card preset-outlined-surface-200-800 p-6">
				<div class="flex items-center justify-between">
					<div>
						<p class="mb-1 text-sm text-surface-600 dark:text-surface-300">已結算</p>
						<p class="text-3xl font-bold">{stats.settledBillsCount}</p>
					</div>
					<div class="rounded-full bg-surface-500/10 p-3">
						<svg
							class="h-8 w-8 text-surface-500"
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
					</div>
				</div>
			</div>
		</div>

		<!-- Guild Filter (Optional) -->
		{#if guilds.length > 0}
			<div class="card preset-outlined-surface-200-800 p-4">
				<label for="guild-filter" class="label mb-2">
					<span>篩選伺服器</span>
				</label>
				<select
					id="guild-filter"
					class="select flex h-10 w-full md:w-64"
					onchange={(e) => handleGuildFilter((e.target as HTMLSelectElement).value || null)}
				>
					<option value="">所有伺服器</option>
					{#each guilds as guild}
						<option value={guild.id} selected={selectedGuildId === guild.id}>
							{guild.name}
						</option>
					{/each}
				</select>
			</div>
		{/if}

		<!-- Recent Bills -->
		<div class="card preset-outlined-surface-200-800">
			<header class="flex items-center justify-between p-4">
				<h2 class="h2">最近的帳單</h2>
				<a href="/bills" class="btn preset-tonal-primary btn-sm">
					查看全部
					<svg class="ml-1 h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M9 5l7 7-7 7"
						/>
					</svg>
				</a>
			</header>

			<section class="p-4">
				{#if recentBills.length === 0}
					<div class="space-y-4 py-12 text-center">
						<svg
							class="mx-auto h-16 w-16 text-surface-400"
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
						<p class="text-surface-500">尚無帳單</p>
						<a href="/bills/new" class="btn preset-filled-primary-500">建立第一個帳單</a>
					</div>
				{:else}
					<div class="space-y-4">
						{#each recentBills as bill}
							<a
								href="/bills/{bill._id}"
								class="block divide-y overflow-hidden card preset-outlined-surface-500 p-4 hover:preset-tonal-surface"
							>
								<div class="flex items-center justify-between">
									<div class="flex-1 space-y-2">
										<div class="flex items-center gap-3">
											<h3 class="h3">{bill.title}</h3>
											<span
												class="badge {bill.status === 'open'
													? 'preset-filled-success-500'
													: 'preset-filled-surface-500'}"
											>
												{bill.status === 'open' ? '進行中' : '已結算'}
											</span>
										</div>
										{#if bill.description}
											<p class="text-sm text-surface-600 dark:text-surface-300">
												{bill.description}
											</p>
										{/if}
										<div class="flex items-center gap-4 text-sm text-surface-500">
											<span>{formatDate(bill.created_at)}</span>
											<span>{bill.participants.length} 位參與者</span>
											{#if bill.guild_id}
												<span class="flex items-center gap-1">
													<svg class="h-4 w-4 fill-current" viewBox="0 0 24 24">
														<path
															d="M20.317 4.37a19.791 19.791 0 0 0-4.885-1.515a.074.074 0 0 0-.079.037c-.21.375-.444.864-.608 1.25a18.27 18.27 0 0 0-5.487 0a12.64 12.64 0 0 0-.617-1.25a.077.077 0 0 0-.079-.037A19.736 19.736 0 0 0 3.677 4.37a.07.07 0 0 0-.032.027C.533 9.046-.32 13.58.099 18.057a.082.082 0 0 0 .031.057a19.9 19.9 0 0 0 5.993 3.03a.078.078 0 0 0 .084-.028a14.09 14.09 0 0 0 1.226-1.994a.076.076 0 0 0-.041-.106a13.107 13.107 0 0 1-1.872-.892a.077.077 0 0 1-.008-.128a10.2 10.2 0 0 0 .372-.292a.074.074 0 0 1 .077-.01c3.928 1.793 8.18 1.793 12.062 0a.074.074 0 0 1 .078.01c.12.098.246.198.373.292a.077.077 0 0 1-.006.127a12.299 12.299 0 0 1-1.873.892a.077.077 0 0 0-.041.107c.36.698.772 1.362 1.225 1.993a.076.076 0 0 0 .084.028a19.839 19.839 0 0 0 6.002-3.03a.077.077 0 0 0 .032-.054c.5-5.177-.838-9.674-3.549-13.66a.061.061 0 0 0-.031-.03zM8.02 15.33c-1.183 0-2.157-1.085-2.157-2.419c0-1.333.956-2.419 2.157-2.419c1.21 0 2.176 1.096 2.157 2.42c0 1.333-.956 2.418-2.157 2.418zm7.975 0c-1.183 0-2.157-1.085-2.157-2.419c0-1.333.955-2.419 2.157-2.419c1.21 0 2.176 1.096 2.157 2.42c0 1.333-.946 2.418-2.157 2.418z"
														/>
													</svg>
													Discord
												</span>
											{/if}
										</div>
									</div>
									<div class="text-right">
										<p class="text-3xl font-bold">${formatAmount(bill.total_amount)}</p>
									</div>
								</div>
							</a>
						{/each}
					</div>
				{/if}
			</section>
		</div>

		<!-- Quick Actions -->
		<div class="flex gap-4">
			<a href="/bills/new" class="btn flex-1 preset-filled-primary-500 md:flex-none">
				建立新帳單
			</a>
			<a href="/bills" class="btn flex-1 preset-tonal-primary md:flex-none">查看所有帳單</a>
		</div>
	{/if}

	<!-- Error Message -->
	{#if error}
		<aside class="alert preset-filled-error-500">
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
