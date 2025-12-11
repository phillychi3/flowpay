<script lang="ts">
	import { onMount } from 'svelte';
	import { loadGuilds, getGuilds } from '$lib/stores/guilds.svelte';
	import { apiClient } from '$lib/api';
	import type { Guild } from '$lib/types';
	import LoadingSpinner from './LoadingSpinner.svelte';

	interface Props {
		value: string | null;
		onchange: (guildId: string | null) => void;
		required?: boolean;
		label?: string;
		placeholder?: string;
	}

	let {
		value = $bindable(null),
		onchange,
		required = false,
		label = 'Discord 伺服器',
		placeholder = '選擇伺服器'
	}: Props = $props();

	let guilds = $state<Guild[]>([]);
	let botGuilds = $state<Guild[]>([]);
	let isLoading = $state(false);
	let error = $state('');
	let searchTerm = $state('');

	// 建立 Bot guilds ID Set 用於快速查找
	const botGuildIds = $derived(new Set(botGuilds.map((g) => g.id)));

	// 只顯示 Bot 已加入的伺服器
	const availableGuilds = $derived(guilds.filter((g) => botGuildIds.has(g.id)));

	// 篩選後的 Guilds
	const filteredGuilds = $derived(
		searchTerm
			? availableGuilds.filter((g) => g.name.toLowerCase().includes(searchTerm.toLowerCase()))
			: availableGuilds
	);

	onMount(async () => {
		isLoading = true;
		try {
			// 同時取得使用者伺服器和 Bot 伺服器
			const [userGuildsResult, botGuildsResult] = await Promise.allSettled([
				loadGuilds().then(() => getGuilds()),
				apiClient.getBotGuilds()
			]);

			if (userGuildsResult.status === 'fulfilled') {
				guilds = userGuildsResult.value;
			} else {
				throw new Error('載入使用者伺服器失敗');
			}

			if (botGuildsResult.status === 'fulfilled') {
				botGuilds = botGuildsResult.value;
			} else {
				// Bot 伺服器載入失敗不阻擋整個流程,但顯示警告
				console.warn('載入 Bot 伺服器列表失敗:', botGuildsResult.reason);
				error = 'Bot 服務暫時無法使用,無法確認可用伺服器';
			}
		} catch (err) {
			error = err instanceof Error ? err.message : '載入伺服器列表失敗';
		} finally {
			isLoading = false;
		}
	});

	function handleChange(event: Event) {
		const target = event.target as HTMLSelectElement;
		const newValue = target.value || null;
		value = newValue;
		if (onchange) {
			onchange(newValue);
		}
	}
</script>

<div class="space-y-2">
	<label for="guild-selector" class="label">
		<span>{label}{required ? ' *' : ''}</span>
	</label>

	{#if isLoading}
		<div class="flex justify-center p-4">
			<LoadingSpinner size="sm" message="載入伺服器..." />
		</div>
	{:else if error}
		<div class="alert preset-filled-error-500 text-sm">
			<p>{error}</p>
		</div>
	{:else if availableGuilds.length === 0}
		<div class="alert preset-tonal-warning text-sm">
			<p>沒有可用的伺服器</p>
			<p class="mt-1 text-xs">請確認 Bot 已加入您的 Discord 伺服器</p>
		</div>
	{:else}
		<!-- 搜尋框 -->
		{#if availableGuilds.length > 5}
			<input type="text" bind:value={searchTerm} placeholder="搜尋伺服器..." class="input mb-2" />
		{/if}

		<!-- 選擇器 -->
		<select
			id="guild-selector"
			class="select"
			value={value || ''}
			onchange={handleChange}
			{required}
		>
			<option value="">{placeholder}</option>
			{#each filteredGuilds as guild}
				<option value={guild.id}>
					{guild.name}
				</option>
			{/each}
		</select>

		{#if searchTerm && filteredGuilds.length === 0}
			<p class="mt-1 text-sm text-surface-500">找不到符合的伺服器</p>
		{/if}
	{/if}
</div>
