<script lang="ts">
	import { onMount } from 'svelte';
	import { goto } from '$app/navigation';
	import { page } from '$app/stores';
	import { isAuthenticated, getCurrentUser } from '$lib/stores/auth.svelte';
	import { loadBill, getCurrentBill, getIsLoading, getError } from '$lib/stores/bills.svelte';
	import { loadGuildMembers, getGuildMembers } from '$lib/stores/guilds.svelte';
	import {
		ItemCard,
		LoadingSpinner,
		ErrorAlert,
		ItemFormModal,
		ParticipantModal,
		OCRModal
	} from '$lib/components';
	import { apiClient } from '$lib/api';
	import type { BillDetail, Item, ItemCreate, GuildMember } from '$lib/types';

	let billId = $state('');
	let bill = $state<BillDetail | null>(null);
	let isLoading = $state(false);
	let error = $state('');

	let guildMembers = $state<GuildMember[]>([]);
	let isMembersLoading = $state(false);

	let isAddItemModalOpen = $state(false);
	let isEditItemModalOpen = $state(false);
	let editingItem = $state<Item | null>(null);
	let isAddParticipantModalOpen = $state(false);
	let isOCRModalOpen = $state(false);

	onMount(async () => {
		if (!isAuthenticated()) {
			goto('/login?redirect=/bills/' + $page.params.id);
			return;
		}

		const id = $page.params.id;
		if (!id) {
			error = '無效的帳單 ID';
			return;
		}
		billId = id;

		await loadBillData();
	});

	async function loadBillData() {
		isLoading = true;
		error = '';
		try {
			await loadBill(billId);
			bill = getCurrentBill();

			// 如果有 guild_id,載入 guild members
			if (bill && bill.guild_id) {
				await loadGuildMembersData(bill.guild_id);
			}
		} catch (err) {
			if (err instanceof Error) {
				if (err.message.includes('404') || err.message.includes('not found')) {
					error = '找不到此帳單';
				} else if (err.message.includes('403') || err.message.includes('permission')) {
					error = '您沒有權限查看此帳單';
				} else {
					error = err.message;
				}
			} else {
				error = '載入帳單失敗';
			}
		} finally {
			isLoading = false;
		}
	}

	async function loadGuildMembersData(guildId: string) {
		isMembersLoading = true;
		try {
			await loadGuildMembers(guildId);
			guildMembers = getGuildMembers(guildId);
		} catch (err) {
			console.error('載入 guild members 失敗:', err);
		} finally {
			isMembersLoading = false;
		}
	}

	async function handleAddItemSubmit(itemData: ItemCreate) {
		try {
			await apiClient.createItem(billId, itemData);
			await loadBillData();
		} catch (err) {
			throw err;
		}
	}

	async function handleEditItemSubmit(itemData: ItemCreate) {
		if (!editingItem) return;

		try {
			await apiClient.updateItem(billId, editingItem._id, itemData);
			await loadBillData();
			editingItem = null;
		} catch (err) {
			throw err;
		}
	}

	async function handleDeleteItem(item: Item) {
		if (!confirm(`確定要刪除項目「${item.name}」嗎?`)) {
			return;
		}

		try {
			await apiClient.deleteItem(billId, item._id);
			await loadBillData();
		} catch (err) {
			if (err instanceof Error) {
				alert('刪除失敗: ' + err.message);
			} else {
				alert('刪除項目失敗');
			}
		}
	}
	function handleEditItem(item: Item) {
		editingItem = item;
		isEditItemModalOpen = true;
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

	function formatAmount(amount: number): string {
		return (amount / 100).toFixed(2);
	}

	function handleEditBill() {
		// TODO: 實作編輯帳單功能
		alert('編輯功能尚未實作');
	}

	function handleAddParticipant() {
		isAddParticipantModalOpen = true;
	}

	async function handleAddParticipantSubmit(userId: string) {
		try {
			await apiClient.addParticipant(billId, userId);
			await loadBillData();
		} catch (err) {
			throw err;
		}
	}

	async function handleRemoveParticipant(userId: string, username: string) {
		if (!confirm(`確定要移除參與者「${username}」嗎?`)) {
			return;
		}

		try {
			await apiClient.removeParticipant(billId, userId);
			await loadBillData();
		} catch (err) {
			if (err instanceof Error) {
				alert('移除失敗: ' + err.message);
			} else {
				alert('移除參與者失敗');
			}
		}
	}

	function handleBack() {
		goto('/bills');
	}
</script>

<div class="container mx-auto max-w-6xl p-4 md:p-8">
	<!-- Loading State -->
	{#if isLoading && !bill}
		<div class="flex h-64 items-center justify-center">
			<LoadingSpinner size="lg" message="載入帳單中..." />
		</div>
	{:else if error}
		<!-- Error State -->
		<div class="space-y-6">
			<ErrorAlert title="載入失敗" message={error} />
			<div class="flex justify-center">
				<button onclick={handleBack} class="btn preset-filled-primary-500">返回帳單列表</button>
			</div>
		</div>
	{:else if bill}
		<!-- Header -->
		<div class="mb-8">
			<div class="mb-4 flex items-center gap-3">
				<button
					onclick={handleBack}
					class="btn-icon preset-tonal-surface"
					aria-label="返回帳單列表"
				>
					<svg class="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M10 19l-7-7m0 0l7-7m-7 7h18"
						/>
					</svg>
				</button>
				<div class="flex-1">
					<div class="mb-2 flex items-center gap-3">
						<h1 class="h1">{bill.title}</h1>
						<span
							class="badge {bill.status === 'open'
								? 'preset-filled-success-500'
								: 'preset-filled-surface-500'}"
						>
							{bill.status === 'open' ? '進行中' : '已結算'}
						</span>
					</div>
					{#if bill.description}
						<p class="text-surface-600 dark:text-surface-300">{bill.description}</p>
					{/if}
				</div>
				{#if bill.status === 'open' && bill.creator_id === getCurrentUser()?.discord_id}
					<button onclick={handleEditBill} class="btn preset-tonal-surface">
						<svg class="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path
								stroke-linecap="round"
								stroke-linejoin="round"
								stroke-width="2"
								d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"
							/>
						</svg>
						編輯
					</button>
				{/if}
			</div>

			<!-- Bill Info Cards -->
			<div class="grid grid-cols-1 gap-4 md:grid-cols-3">
				<!-- Total Amount -->
				<div class="card preset-outlined-surface-200-800 p-4">
					<p class="mb-1 text-sm text-surface-600 dark:text-surface-300">總金額</p>
					<p class="text-3xl font-bold text-primary-500">${formatAmount(bill.total_amount)}</p>
				</div>

				<!-- Created Date -->
				<div class="card preset-outlined-surface-200-800 p-4">
					<p class="mb-1 text-sm text-surface-600 dark:text-surface-300">建立時間</p>
					<p class="text-lg font-medium">{formatDate(bill.created_at)}</p>
				</div>

				<!-- Participants Count -->
				<div class="card preset-outlined-surface-200-800 p-4">
					<p class="mb-1 text-sm text-surface-600 dark:text-surface-300">參與者</p>
					<p class="text-lg font-medium">{bill.participants.length} 人</p>
				</div>
			</div>
		</div>

		<div class="grid grid-cols-1 gap-6 lg:grid-cols-3">
			<!-- Left Column: Items -->
			<div class="space-y-6 lg:col-span-2">
				<!-- Items Section -->
				<div class="card preset-outlined-surface-200-800">
					<header class="flex items-center justify-between p-4">
						<h2 class="h2">項目清單</h2>
						{#if bill.status === 'open'}
							<div class="flex gap-2">
								<button
									onclick={() => (isOCRModalOpen = true)}
									class="btn preset-tonal-secondary btn-sm"
									title="掃描收據"
								>
									<svg class="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
										<path
											stroke-linecap="round"
											stroke-linejoin="round"
											stroke-width="2"
											d="M3 9a2 2 0 012-2h.93a2 2 0 001.664-.89l.812-1.22A2 2 0 0110.07 4h3.86a2 2 0 011.664.89l.812 1.22A2 2 0 0018.07 7H19a2 2 0 012 2v9a2 2 0 01-2 2H5a2 2 0 01-2-2V9z"
										/>
										<path
											stroke-linecap="round"
											stroke-linejoin="round"
											stroke-width="2"
											d="M15 13a3 3 0 11-6 0 3 3 0 016 0z"
										/>
									</svg>
									掃描收據
								</button>
								<button
									onclick={() => (isAddItemModalOpen = true)}
									class="btn preset-filled-primary-500 btn-sm"
								>
									<svg class="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
										<path
											stroke-linecap="round"
											stroke-linejoin="round"
											stroke-width="2"
											d="M12 4v16m8-8H4"
										/>
									</svg>
									新增項目
								</button>
							</div>
						{/if}
					</header>

					<section class="p-4">
						{#if bill.items.length === 0}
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
										d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2"
									/>
								</svg>
								<p class="text-surface-500">尚無項目</p>
								{#if bill.status === 'open'}
									<button
										onclick={() => (isAddItemModalOpen = true)}
										class="btn preset-filled-primary-500"
									>
										新增第一個項目
									</button>
								{/if}
							</div>
						{:else}
							<div class="space-y-3">
								{#each bill.items as item}
									<ItemCard
										{item}
										showActions={bill.status === 'open'}
										onEdit={() => handleEditItem(item)}
										onDelete={() => handleDeleteItem(item)}
									/>
								{/each}
							</div>
						{/if}
					</section>
				</div>
			</div>

			<!-- Right Column: Participants & Actions -->
			<div class="space-y-6">
				<!-- Participants Section -->
				<div class="card preset-outlined-surface-200-800">
					<header class="flex items-center justify-between p-4">
						<h2 class="h3">參與者</h2>
						{#if bill.status === 'open'}
							<button onclick={handleAddParticipant} class="btn preset-tonal-primary btn-sm">
								<svg class="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
									<path
										stroke-linecap="round"
										stroke-linejoin="round"
										stroke-width="2"
										d="M12 4v16m8-8H4"
									/>
								</svg>
								新增
							</button>
						{/if}
					</header>

					<section class="p-4">
						<div class="space-y-2">
							{#each bill.participants as participantId}
								{@const member = guildMembers.find((m) => m.discord_id === participantId)}
								{@const displayName = member?.username || participantId}
								{@const isCreator = participantId === bill.creator_id}
								{@const canRemove = bill.status === 'open' && !isCreator}

								<div
									class="group flex items-center gap-3 rounded p-2 hover:bg-surface-100 dark:hover:bg-surface-800"
								>
									<!-- Avatar -->
									{#if member?.avatar_url}
										<img src={member.avatar_url} alt={displayName} class="h-10 w-10 rounded-full" />
									{:else}
										<div
											class="flex h-10 w-10 items-center justify-center rounded-full bg-primary-500 font-bold text-white"
										>
											{displayName.charAt(0).toUpperCase()}
										</div>
									{/if}

									<!-- User Info -->
									<div class="min-w-0 flex-1">
										<p class="truncate font-medium">{displayName}</p>
										<p class="truncate text-xs text-surface-500">ID: {participantId}</p>
									</div>

									<!-- Badges & Actions -->
									<div class="flex items-center gap-2">
										{#if isCreator}
											<span class="badge preset-filled-primary-500">建立者</span>
										{/if}

										{#if canRemove}
											<button
												onclick={() => handleRemoveParticipant(participantId, displayName)}
												class="btn-icon btn-icon-sm preset-filled-error-500 opacity-0 transition-opacity group-hover:opacity-100"
												aria-label="移除參與者"
												title="移除參與者"
											>
												<svg class="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
													<path
														stroke-linecap="round"
														stroke-linejoin="round"
														stroke-width="2"
														d="M6 18L18 6M6 6l12 12"
													/>
												</svg>
											</button>
										{/if}
									</div>
								</div>
							{/each}
						</div>
					</section>
				</div>

				<!-- Guild Info (if exists) -->
				{#if bill.guild_id}
					<div class="card preset-outlined-surface-200-800 p-4">
						<div class="flex items-center gap-3">
							<svg class="h-8 w-8 fill-current text-primary-500" viewBox="0 0 24 24">
								<path
									d="M20.317 4.37a19.791 19.791 0 0 0-4.885-1.515a.074.074 0 0 0-.079.037c-.21.375-.444.864-.608 1.25a18.27 18.27 0 0 0-5.487 0a12.64 12.64 0 0 0-.617-1.25a.077.077 0 0 0-.079-.037A19.736 19.736 0 0 0 3.677 4.37a.07.07 0 0 0-.032.027C.533 9.046-.32 13.58.099 18.057a.082.082 0 0 0 .031.057a19.9 19.9 0 0 0 5.993 3.03a.078.078 0 0 0 .084-.028a14.09 14.09 0 0 0 1.226-1.994a.076.076 0 0 0-.041-.106a13.107 13.107 0 0 1-1.872-.892a.077.077 0 0 1-.008-.128a10.2 10.2 0 0 0 .372-.292a.074.074 0 0 1 .077-.01c3.928 1.793 8.18 1.793 12.062 0a.074.074 0 0 1 .078.01c.12.098.246.198.373.292a.077.077 0 0 1-.006.127a12.299 12.299 0 0 1-1.873.892a.077.077 0 0 0-.041.107c.36.698.772 1.362 1.225 1.993a.076.076 0 0 0 .084.028a19.839 19.839 0 0 0 6.002-3.03a.077.077 0 0 0 .032-.054c.5-5.177-.838-9.674-3.549-13.66a.061.061 0 0 0-.031-.03zM8.02 15.33c-1.183 0-2.157-1.085-2.157-2.419c0-1.333.956-2.419 2.157-2.419c1.21 0 2.176 1.096 2.157 2.42c0 1.333-.956 2.418-2.157 2.418zm7.975 0c-1.183 0-2.157-1.085-2.157-2.419c0-1.333.955-2.419 2.157-2.419c1.21 0 2.176 1.096 2.157 2.42c0 1.333-.946 2.418-2.157 2.418z"
								/>
							</svg>
							<div>
								<p class="text-sm text-surface-600 dark:text-surface-300">Discord 伺服器</p>
								<p class="font-medium">{bill.guild_id}</p>
							</div>
						</div>
					</div>
				{/if}

				<!-- Action Buttons -->
				<div class="space-y-3">
					{#if bill.status === 'open' && bill.items.length > 0}
						<button
							onclick={() => goto(`/bills/${billId}/settlement`)}
							class="btn w-full preset-filled-success-500"
						>
							<svg class="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
								<path
									stroke-linecap="round"
									stroke-linejoin="round"
									stroke-width="2"
									d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"
								/>
							</svg>
							建立結算
						</button>
					{:else if bill.status === 'settled'}
						<button
							onclick={() => goto(`/bills/${billId}/settlement`)}
							class="btn w-full preset-tonal-surface"
						>
							<svg class="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
								<path
									stroke-linecap="round"
									stroke-linejoin="round"
									stroke-width="2"
									d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"
								/>
								<path
									stroke-linecap="round"
									stroke-linejoin="round"
									stroke-width="2"
									d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z"
								/>
							</svg>
							查看結算結果
						</button>
					{/if}

					<button onclick={handleBack} class="btn w-full preset-tonal-surface">返回列表</button>
				</div>
			</div>
		</div>
	{/if}
</div>

<!-- Add Item Modal -->
{#if bill}
	<ItemFormModal
		bind:isOpen={isAddItemModalOpen}
		participants={bill.participants}
		onClose={() => (isAddItemModalOpen = false)}
		onSubmit={handleAddItemSubmit}
	/>

	<!-- Edit Item Modal -->
	{#if editingItem}
		<ItemFormModal
			bind:isOpen={isEditItemModalOpen}
			participants={bill.participants}
			onClose={() => {
				isEditItemModalOpen = false;
				editingItem = null;
			}}
			onSubmit={handleEditItemSubmit}
			initialData={editingItem}
		/>
	{/if}

	<!-- Add Participant Modal -->
	<ParticipantModal
		bind:isOpen={isAddParticipantModalOpen}
		guildId={bill.guild_id}
		members={guildMembers}
		existingParticipants={bill.participants}
		onClose={() => (isAddParticipantModalOpen = false)}
		onSubmit={handleAddParticipantSubmit}
	/>

	<!-- OCR Modal -->
	<OCRModal
		bind:isOpen={isOCRModalOpen}
		{billId}
		payerId={getCurrentUser()?.discord_id || bill.creator_id}
		onClose={() => (isOCRModalOpen = false)}
		onSuccess={loadBillData}
	/>
{/if}
