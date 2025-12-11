<script lang="ts">
	import { loadGuildMembers, getGuildMembers } from '$lib/stores/guilds.svelte';
	import { getCurrentUser } from '$lib/stores/auth.svelte';
	import type { GuildMember } from '$lib/types';
	import LoadingSpinner from './LoadingSpinner.svelte';

	interface Props {
		guildId: string | null;
		value: string[];
		onchange: (memberIds: string[]) => void;
		required?: boolean;
		label?: string;
		preselectCurrentUser?: boolean;
	}

	let {
		guildId,
		value = $bindable([]),
		onchange,
		required = false,
		label = '參與者',
		preselectCurrentUser = true
	}: Props = $props();

	let members = $state<GuildMember[]>([]);
	let isLoading = $state(false);
	let error = $state('');
	let searchTerm = $state('');

	// 篩選後的成員
	const filteredMembers = $derived(
		searchTerm
			? members.filter((m) => m.username.toLowerCase().includes(searchTerm.toLowerCase()))
			: members
	);

	// 當 guildId 改變時載入成員
	$effect(() => {
		if (guildId) {
			loadMembers(guildId);
		} else {
			members = [];
			value = [];
		}
	});

	async function loadMembers(id: string) {
		isLoading = true;
		error = '';
		try {
			await loadGuildMembers(id);
			members = getGuildMembers(id);

			// 預選當前使用者
			if (preselectCurrentUser && value.length === 0) {
				const currentUser = getCurrentUser();
				if (currentUser && members.some((m) => m.discord_id === currentUser.discord_id)) {
					value = [currentUser.discord_id];
					if (onchange) {
						onchange(value);
					}
				}
			}
		} catch (err) {
			error = err instanceof Error ? err.message : '載入成員列表失敗';
		} finally {
			isLoading = false;
		}
	}

	function toggleMember(memberId: string) {
		if (value.includes(memberId)) {
			value = value.filter((id) => id !== memberId);
		} else {
			value = [...value, memberId];
		}
		if (onchange) {
			onchange(value);
		}
	}

	function selectAll() {
		value = members.map((m) => m.discord_id);
		if (onchange) {
			onchange(value);
		}
	}

	function clearAll() {
		value = [];
		if (onchange) {
			onchange(value);
		}
	}
</script>

<div class="space-y-2">
	<div class="label">
		<span>{label}{required ? ' *' : ''}</span>
	</div>

	{#if !guildId}
		<div class="alert preset-tonal-warning text-sm">
			<p>請先選擇 Discord 伺服器</p>
		</div>
	{:else if isLoading}
		<div class="flex justify-center p-4">
			<LoadingSpinner size="sm" message="載入成員..." />
		</div>
	{:else if error}
		<div class="alert preset-filled-error-500 text-sm">
			<p>{error}</p>
		</div>
	{:else if members.length === 0}
		<div class="alert preset-tonal-warning text-sm">
			<p>此伺服器沒有可用成員</p>
		</div>
	{:else}
		<!-- 搜尋框和操作按鈕 -->
		<div class="mb-2 flex gap-2">
			<input type="text" bind:value={searchTerm} placeholder="搜尋成員..." class="input flex-1" />
			<button onclick={selectAll} class="btn preset-tonal-primary btn-sm"> 全選 </button>
			<button onclick={clearAll} class="btn preset-tonal-surface btn-sm"> 清除 </button>
		</div>

		<!-- 成員列表 -->
		<div class="max-h-64 overflow-y-auto card preset-outlined-surface-200-800">
			{#if filteredMembers.length === 0}
				<div class="p-4 text-center text-sm text-surface-500">找不到符合的成員</div>
			{:else}
				<div class="divide-y divide-surface-200 dark:divide-surface-800">
					{#each filteredMembers as member}
						<label
							class="flex cursor-pointer items-center gap-3 p-3 hover:bg-surface-100 dark:hover:bg-surface-800"
						>
							<input
								type="checkbox"
								checked={value.includes(member.discord_id)}
								onchange={() => toggleMember(member.discord_id)}
								class="checkbox"
							/>
							{#if member.avatar_url}
								<img src={member.avatar_url} alt={member.username} class="h-8 w-8 rounded-full" />
							{:else}
								<div
									class="flex h-8 w-8 items-center justify-center rounded-full bg-surface-300 text-sm font-bold dark:bg-surface-700"
								>
									{member.username[0].toUpperCase()}
								</div>
							{/if}
							<div class="flex-1">
								<p class="font-medium">{member.username}</p>
								<p class="text-xs text-surface-500">ID: {member.discord_id}</p>
							</div>
						</label>
					{/each}
				</div>
			{/if}
		</div>

		<!-- 已選擇數量 -->
		<p class="text-sm text-surface-600 dark:text-surface-300">
			已選擇 {value.length} 位成員
		</p>
	{/if}
</div>
