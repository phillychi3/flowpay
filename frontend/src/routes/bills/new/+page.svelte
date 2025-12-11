<script lang="ts">
	import { onMount } from 'svelte';
	import { goto } from '$app/navigation';
	import { isAuthenticated } from '$lib/stores/auth.svelte';
	import { addBill } from '$lib/stores/bills.svelte';
	import {
		loadGuilds,
		loadGuildMembers,
		getGuilds,
		getGuildMembers
	} from '$lib/stores/guilds.svelte';
	import { GuildSelector, MemberSelector, LoadingSpinner, ErrorAlert } from '$lib/components';
	import type { Guild, GuildMember } from '$lib/types';

	let title = $state('');
	let description = $state('');
	let selectedGuildId = $state<string | null>(null);
	let selectedMemberIds = $state<string[]>([]);

	let guilds = $state<Guild[]>([]);
	let members = $state<GuildMember[]>([]);
	let isLoadingGuilds = $state(false);
	let isLoadingMembers = $state(false);
	let isSubmitting = $state(false);
	let error = $state('');

	let errors = $state<Record<string, string>>({});

	onMount(async () => {
		if (!isAuthenticated()) {
			goto('/login?redirect=/bills/new');
			return;
		}

		await loadGuildsData();
	});

	async function loadGuildsData() {
		isLoadingGuilds = true;
		error = '';
		try {
			await loadGuilds();
			guilds = getGuilds();
		} catch (err) {
			error = err instanceof Error ? err.message : '載入伺服器列表失敗';
		} finally {
			isLoadingGuilds = false;
		}
	}

	async function handleGuildChange(guildId: string | null) {
		selectedGuildId = guildId;
		selectedMemberIds = [];
		members = [];
		errors.guild_id = '';

		if (!guildId) return;

		isLoadingMembers = true;
		error = '';
		try {
			await loadGuildMembers(guildId);
			members = getGuildMembers(guildId);
		} catch (err) {
			error = err instanceof Error ? err.message : '載入成員列表失敗';
		} finally {
			isLoadingMembers = false;
		}
	}

	function handleMembersChange(memberIds: string[]) {
		selectedMemberIds = memberIds;
	}

	function validateForm(): boolean {
		errors = {};

		if (!title.trim()) {
			errors.title = '請輸入帳單標題';
		} else if (title.trim().length < 2) {
			errors.title = '標題至少需要 2 個字元';
		} else if (title.trim().length > 100) {
			errors.title = '標題不能超過 100 個字元';
		}

		if (!selectedGuildId) {
			errors.guild_id = '請選擇 Discord 伺服器';
		}

		if (description.trim().length > 500) {
			errors.description = '描述不能超過 500 個字元';
		}

		return Object.keys(errors).length === 0;
	}

	async function handleSubmit() {
		if (!validateForm()) {
			return;
		}

		isSubmitting = true;
		error = '';

		try {
			const newBill = await addBill({
				title: title.trim(),
				description: description.trim() || undefined,
				guild_id: selectedGuildId || undefined,
				participants: selectedMemberIds.length > 0 ? selectedMemberIds : undefined
			});

			goto(`/bills/${newBill._id}`);
		} catch (err) {
			if (err instanceof Error) {
				if (err.message.includes('not a member') || err.message.includes('成員')) {
					error = '選擇的參與者必須是該伺服器的成員';
				} else {
					error = err.message;
				}
			} else {
				error = '建立帳單失敗,請稍後再試';
			}
		} finally {
			isSubmitting = false;
		}
	}

	function handleCancel() {
		goto('/bills');
	}
</script>

<div class="container mx-auto max-w-4xl p-4 md:p-8">
	<!-- Header -->
	<div class="mb-8">
		<div class="mb-2 flex items-center gap-3">
			<button
				onclick={handleCancel}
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
			<h1 class="h1">建立新帳單</h1>
		</div>
		<p class="text-surface-600 dark:text-surface-300">填寫帳單資訊以開始分帳</p>
	</div>

	<!-- Loading State (初次載入 Guilds) -->
	{#if isLoadingGuilds}
		<div class="flex h-64 items-center justify-center">
			<LoadingSpinner size="lg" message="載入伺服器列表中..." />
		</div>
	{:else if guilds.length === 0}
		<!-- No Guilds Available -->
		<div class="card preset-outlined-surface-200-800 p-12 text-center">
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
					d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
				/>
			</svg>
			<h3 class="mb-2 h3">無可用的 Discord 伺服器</h3>
			<p class="mb-6 text-surface-600 dark:text-surface-300">
				請確認您已登入 Discord 並加入至少一個伺服器
			</p>
			<button onclick={loadGuildsData} class="btn preset-filled-primary-500">重新載入</button>
		</div>
	{:else}
		<!-- Create Bill Form -->
		<form
			onsubmit={(e) => {
				e.preventDefault();
				handleSubmit();
			}}
			class="space-y-6"
		>
			<!-- General Error Alert -->
			{#if error}
				<ErrorAlert title="建立失敗" message={error} onClose={() => (error = '')} />
			{/if}

			<!-- Form Card -->
			<div class="card preset-outlined-surface-200-800">
				<div class="space-y-6 p-6">
					<!-- Guild Selector -->
					<div>
						<label for="guild-selector" class="label mb-2">
							<span>Discord 伺服器 <span class="text-error-500">*</span></span>
						</label>
						<GuildSelector value={selectedGuildId} onchange={handleGuildChange} />
						{#if errors.guild_id}
							<p class="mt-1 text-sm text-error-500">{errors.guild_id}</p>
						{/if}
						<p class="mt-1 text-sm text-surface-500">選擇此帳單所屬的 Discord 伺服器</p>
					</div>

					<!-- Title -->
					<div>
						<label for="title" class="label mb-2">
							<span>帳單標題 <span class="text-error-500">*</span></span>
						</label>
						<input
							id="title"
							type="text"
							class="input"
							placeholder="例如: 聚餐分帳"
							bind:value={title}
							oninput={() => (errors.title = '')}
							disabled={isSubmitting}
							maxlength="100"
						/>
						{#if errors.title}
							<p class="mt-1 text-sm text-error-500">{errors.title}</p>
						{/if}
					</div>

					<!-- Description -->
					<div>
						<label for="description" class="label mb-2">
							<span>描述 (選填)</span>
						</label>
						<textarea
							id="description"
							class="textarea"
							placeholder="描述這個帳單的用途或備註..."
							bind:value={description}
							oninput={() => (errors.description = '')}
							disabled={isSubmitting}
							rows="4"
							maxlength="500"
						></textarea>
						{#if errors.description}
							<p class="mt-1 text-sm text-error-500">{errors.description}</p>
						{/if}
						<p class="mt-1 text-sm text-surface-500">
							{description.length} / 500 字元
						</p>
					</div>

					<!-- Member Selector -->
					{#if selectedGuildId}
						<div>
							<label for="member-selector" class="label mb-2">
								<span>參與者 (選填)</span>
							</label>
							{#if isLoadingMembers}
								<div class="flex items-center justify-center py-8">
									<LoadingSpinner size="md" message="載入成員列表中..." />
								</div>
							{:else if members.length > 0}
								<MemberSelector
									guildId={selectedGuildId}
									value={selectedMemberIds}
									onchange={handleMembersChange}
									preselectCurrentUser={true}
								/>
								<p class="mt-1 text-sm text-surface-500">選擇參與此帳單的成員 (稍後也可以新增)</p>
							{:else}
								<div class="card preset-tonal-warning p-4">
									<p class="text-sm">無法載入此伺服器的成員列表</p>
								</div>
							{/if}
						</div>
					{:else}
						<div class="card preset-tonal-surface p-4">
							<p class="text-sm text-surface-600 dark:text-surface-300">
								請先選擇 Discord 伺服器以載入成員列表
							</p>
						</div>
					{/if}
				</div>
			</div>

			<!-- Action Buttons -->
			<div class="flex justify-end gap-4">
				<button
					type="button"
					onclick={handleCancel}
					class="btn preset-tonal-surface"
					disabled={isSubmitting}
				>
					取消
				</button>
				<button
					type="submit"
					class="btn min-w-[120px] preset-filled-primary-500"
					disabled={isSubmitting}
				>
					{#if isSubmitting}
						<span class="flex items-center gap-2">
							<LoadingSpinner size="sm" />
							建立中...
						</span>
					{:else}
						建立帳單
					{/if}
				</button>
			</div>
		</form>
	{/if}
</div>
