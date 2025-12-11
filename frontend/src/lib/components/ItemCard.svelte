<script lang="ts">
	import type { Item } from '$lib/types';

	interface Props {
		item: Item;
		showActions?: boolean;
		onEdit?: () => void;
		onDelete?: () => void;
	}

	let { item, showActions = false, onEdit, onDelete }: Props = $props();

	function formatAmount(amount: number): string {
		return (amount / 100).toFixed(2);
	}

	function getSplitMethodLabel(method: string): string {
		switch (method) {
			case 'equal':
				return '平均分攤';
			case 'custom':
				return '自訂份數';
			case 'percentage':
				return '按比例';
			default:
				return method;
		}
	}
</script>

<div class="card preset-outlined-surface-200-800 p-4">
	<div class="flex items-center justify-between">
		<div class="flex-1">
			<h4 class="mb-1 text-lg font-semibold">{item.name}</h4>
			<p class="mb-2 text-sm text-surface-600 dark:text-surface-300">
				付款人: {item.payer_id}
				<!-- TODO: 應該顯示使用者名稱 -->
			</p>
			<div class="flex items-center gap-4 text-xs text-surface-500">
				<span class="badge preset-tonal-primary">
					{getSplitMethodLabel(item.split_method)}
				</span>
				<span>{item.participants.length} 位參與者</span>
			</div>
		</div>

		<div class="flex items-center gap-4">
			<div class="text-right">
				<p class="text-sm text-surface-500">金額</p>
				<p class="text-2xl font-bold text-primary-500">
					${formatAmount(item.amount)}
				</p>
			</div>

			{#if showActions}
				<div class="flex gap-2">
					{#if onEdit}
						<button onclick={onEdit} class="btn preset-tonal-primary btn-sm" aria-label="編輯項目">
							<svg class="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
								<path
									stroke-linecap="round"
									stroke-linejoin="round"
									stroke-width="2"
									d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"
								/>
							</svg>
						</button>
					{/if}

					{#if onDelete}
						<button onclick={onDelete} class="btn preset-tonal-error btn-sm" aria-label="刪除項目">
							<svg class="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
								<path
									stroke-linecap="round"
									stroke-linejoin="round"
									stroke-width="2"
									d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"
								/>
							</svg>
						</button>
					{/if}
				</div>
			{/if}
		</div>
	</div>
</div>
