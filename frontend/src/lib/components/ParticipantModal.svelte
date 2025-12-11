<script lang="ts">
	import type { GuildMember } from '$lib/types';
	import { LoadingSpinner } from '$lib/components';

	interface Props {
		isOpen: boolean;
		guildId: string | null;
		members: GuildMember[];
		existingParticipants: string[];
		onClose: () => void;
		onSubmit: (userId: string) => Promise<void>;
	}

	let {
		isOpen = $bindable(false),
		guildId,
		members,
		existingParticipants,
		onClose,
		onSubmit
	}: Props = $props();

	// 表單狀態
	let selectedUserId = $state('');
	let searchTerm = $state('');

	// UI 狀態
	let isSubmitting = $state(false);
	let error = $state('');

	// 過濾出尚未參與的成員
	const availableMembers = $derived(
		members.filter((m) => !existingParticipants.includes(m.discord_id))
	);

	// 搜尋過濾
	const filteredMembers = $derived(
		searchTerm
			? availableMembers.filter((m) => m.username.toLowerCase().includes(searchTerm.toLowerCase()))
			: availableMembers
	);

	// 當 modal 開啟時重置表單
	let previousIsOpen = false;
	$effect(() => {
		if (isOpen && !previousIsOpen) {
			resetForm();
		}
		previousIsOpen = isOpen;
	});

	function resetForm() {
		selectedUserId = '';
		searchTerm = '';
		error = '';
		isSubmitting = false;
	}

	async function handleSubmit(e: Event) {
		e.preventDefault();

		// 驗證
		if (!selectedUserId) {
			error = '請選擇一位成員';
			return;
		}

		isSubmitting = true;
		error = '';

		try {
			await onSubmit(selectedUserId);
			isOpen = false;
			onClose();
		} catch (err) {
			if (err instanceof Error) {
				error = err.message;
			} else {
				error = '新增參與者失敗';
			}
		} finally {
			isSubmitting = false;
		}
	}

	function handleCancel() {
		isOpen = false;
		onClose();
	}

	function selectMember(userId: string) {
		selectedUserId = userId;
	}
</script>

{#if isOpen}
	<!-- Modal Backdrop -->
	<!-- svelte-ignore a11y_click_events_have_key_events -->
	<!-- svelte-ignore a11y_no_static_element_interactions -->
	<div
		class="fixed inset-0 z-40 flex items-center justify-center bg-black/50 p-4"
		onclick={handleCancel}
	>
		<!-- Modal Content -->
		<!-- svelte-ignore a11y_click_events_have_key_events -->
		<!-- svelte-ignore a11y_no_static_element_interactions -->
		<div
			class="preset-filled-surface-50-900 flex max-h-[80vh] w-full max-w-lg flex-col card"
			onclick={(e) => e.stopPropagation()}
		>
			<!-- Header -->
			<header class="shrink-0 border-b border-surface-200 p-6 dark:border-surface-800">
				<div class="flex items-center justify-between">
					<h2 class="h2">新增參與者</h2>
					<button
						onclick={handleCancel}
						class="btn-icon preset-tonal-surface"
						disabled={isSubmitting}
						aria-label="關閉"
					>
						<svg class="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path
								stroke-linecap="round"
								stroke-linejoin="round"
								stroke-width="2"
								d="M6 18L18 6M6 6l12 12"
							/>
						</svg>
					</button>
				</div>
			</header>

			<!-- Form -->
			<form onsubmit={handleSubmit} class="flex flex-1 flex-col overflow-hidden">
				<!-- Content (Scrollable) -->
				<div class="flex-1 space-y-4 overflow-y-auto p-6">
					{#if !guildId}
						<div class="alert preset-tonal-warning">
							<p>此帳單沒有關聯的 Discord 伺服器</p>
						</div>
					{:else if availableMembers.length === 0}
						<div class="alert preset-tonal-warning">
							<p>所有伺服器成員都已是參與者</p>
						</div>
					{:else}
						<!-- 搜尋框 -->
						<div>
							<label class="label" for="member-search">
								<span>搜尋成員</span>
							</label>
							<input
								id="member-search"
								type="text"
								bind:value={searchTerm}
								placeholder="輸入成員名稱..."
								class="input"
								disabled={isSubmitting}
							/>
						</div>

						<!-- 成員列表 -->
						<div>
							<p class="label mb-2">
								<span>選擇成員</span>
							</p>

							<div class="max-h-80 overflow-y-auto card preset-outlined-surface-200-800">
								{#if filteredMembers.length === 0}
									<div class="p-4 text-center text-sm text-surface-500">找不到符合的成員</div>
								{:else}
									<div class="divide-y divide-surface-200 dark:divide-surface-800">
										{#each filteredMembers as member}
											<button
												type="button"
												onclick={() => selectMember(member.discord_id)}
												class="flex w-full items-center gap-3 p-3 text-left transition-colors hover:bg-surface-100 dark:hover:bg-surface-800
													{selectedUserId === member.discord_id ? 'bg-primary-100 dark:bg-primary-900/30' : ''}"
												disabled={isSubmitting}
											>
												<!-- Avatar -->
												{#if member.avatar_url}
													<img
														src={member.avatar_url}
														alt={member.username}
														class="h-10 w-10 rounded-full"
													/>
												{:else}
													<div
														class="flex h-10 w-10 items-center justify-center rounded-full bg-primary-500 font-bold text-white"
													>
														{member.username[0].toUpperCase()}
													</div>
												{/if}

												<!-- User Info -->
												<div class="flex-1">
													<p class="font-medium">{member.username}</p>
													<p class="text-xs text-surface-500">ID: {member.discord_id}</p>
												</div>

												<!-- Selected Indicator -->
												{#if selectedUserId === member.discord_id}
													<svg
														class="h-6 w-6 text-primary-500"
														fill="currentColor"
														viewBox="0 0 20 20"
													>
														<path
															fill-rule="evenodd"
															d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z"
															clip-rule="evenodd"
														/>
													</svg>
												{/if}
											</button>
										{/each}
									</div>
								{/if}
							</div>
						</div>

						<!-- Error Message -->
						{#if error}
							<div class="alert preset-filled-error-500">
								<p>{error}</p>
							</div>
						{/if}
					{/if}
				</div>

				<!-- Footer -->
				<footer
					class="flex shrink-0 justify-end gap-3 border-t border-surface-200 p-6 dark:border-surface-800"
				>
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
						class="btn preset-filled-primary-500"
						disabled={isSubmitting || !selectedUserId || availableMembers.length === 0}
					>
						{#if isSubmitting}
							<LoadingSpinner size="sm" />
							<span>新增中...</span>
						{:else}
							新增參與者
						{/if}
					</button>
				</footer>
			</form>
		</div>
	</div>
{/if}
