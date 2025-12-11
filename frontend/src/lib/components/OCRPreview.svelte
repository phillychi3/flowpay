<script lang="ts">
	import type { OCRItem, OCRResult } from '$lib/api/ocr';

	interface Props {
		result: OCRResult;
		onConfirm: (items: OCRItem[]) => Promise<void>;
		onCancel: () => void;
		isSubmitting?: boolean;
	}

	let { result, onConfirm, onCancel, isSubmitting = false }: Props = $props();

	// 可編輯的項目列表
	let editableItems = $state<OCRItem[]>([]);

	// 初始化編輯列表
	$effect(() => {
		editableItems = result.items.map((item) => ({ ...item }));
	});

	// 計算總金額
	let totalAmount = $derived(editableItems.reduce((sum, item) => sum + item.amount, 0));

	function formatAmount(cents: number): string {
		return `$${(cents / 100).toFixed(2)}`;
	}

	function getConfidenceColor(confidence: number): string {
		if (confidence >= 0.8) return 'high';
		if (confidence >= 0.6) return 'medium';
		return 'low';
	}

	function removeItem(index: number) {
		editableItems = editableItems.filter((_, i) => i !== index);
	}

	function updateItemName(index: number, name: string) {
		editableItems[index].name = name;
	}

	function updateItemAmount(index: number, amountStr: string) {
		const amountNum = parseFloat(amountStr);
		if (!isNaN(amountNum) && amountNum >= 0) {
			editableItems[index].amount = Math.round(amountNum * 100);
		}
	}

	async function handleConfirm() {
		if (editableItems.length === 0) return;
		await onConfirm(editableItems);
	}
</script>

<div class="ocr-preview">
	<div class="header">
		<h3>📝 辨識結果</h3>
		<div class="meta">
			<span class="engine">引擎: {result.engine_used}</span>
			<span class="time">{result.processing_time.toFixed(1)}秒</span>
		</div>
	</div>

	{#if editableItems.length === 0}
		<div class="empty-state">
			<p>無法辨識任何項目</p>
			<p class="hint">請確認圖片清晰且包含項目資訊</p>
		</div>
	{:else}
		<div class="items-list">
			{#each editableItems as item, index (index)}
				<div class="item-row">
					<div class="item-info">
						<input
							type="text"
							class="item-name"
							value={item.name}
							oninput={(e) => updateItemName(index, e.currentTarget.value)}
							disabled={isSubmitting}
						/>
						<div class="item-amount-wrapper">
							<span class="currency">$</span>
							<input
								type="number"
								class="item-amount"
								value={(item.amount / 100).toFixed(2)}
								step="0.01"
								min="0"
								oninput={(e) => updateItemAmount(index, e.currentTarget.value)}
								disabled={isSubmitting}
							/>
						</div>
					</div>
					<div class="item-meta">
						<span class="confidence {getConfidenceColor(item.confidence)}">
							{(item.confidence * 100).toFixed(0)}%
						</span>
						<button
							type="button"
							class="remove-btn"
							onclick={() => removeItem(index)}
							disabled={isSubmitting}
							aria-label="移除項目"
						>
							✕
						</button>
					</div>
				</div>
			{/each}
		</div>

		<div class="total">
			<span>總金額</span>
			<span class="total-amount">{formatAmount(totalAmount)}</span>
		</div>
	{/if}

	<div class="actions">
		<button type="button" class="btn-cancel" onclick={onCancel} disabled={isSubmitting}>
			取消
		</button>
		<button
			type="button"
			class="btn-confirm"
			onclick={handleConfirm}
			disabled={isSubmitting || editableItems.length === 0}
		>
			{#if isSubmitting}
				處理中...
			{:else}
				確認新增 ({editableItems.length} 項)
			{/if}
		</button>
	</div>
</div>

<style>
	.ocr-preview {
		background: #1f2937;
		border-radius: 0.75rem;
		padding: 1.5rem;
	}

	.header {
		display: flex;
		justify-content: space-between;
		align-items: center;
		margin-bottom: 1rem;
		padding-bottom: 1rem;
		border-bottom: 1px solid #374151;
	}

	.header h3 {
		margin: 0;
		color: #f9fafb;
	}

	.meta {
		display: flex;
		gap: 1rem;
		font-size: 0.875rem;
		color: #9ca3af;
	}

	.empty-state {
		text-align: center;
		padding: 2rem;
		color: #9ca3af;
	}

	.empty-state .hint {
		font-size: 0.875rem;
		color: #6b7280;
	}

	.items-list {
		display: flex;
		flex-direction: column;
		gap: 0.75rem;
		margin-bottom: 1rem;
		max-height: 300px;
		overflow-y: auto;
	}

	.item-row {
		display: flex;
		justify-content: space-between;
		align-items: center;
		padding: 0.75rem;
		background: #111827;
		border-radius: 0.5rem;
		gap: 0.75rem;
	}

	.item-info {
		display: flex;
		flex: 1;
		gap: 0.75rem;
		align-items: center;
	}

	.item-name {
		flex: 1;
		background: #1f2937;
		border: 1px solid #374151;
		border-radius: 0.375rem;
		padding: 0.5rem;
		color: #f9fafb;
		font-size: 0.875rem;
	}

	.item-name:focus {
		outline: none;
		border-color: #60a5fa;
	}

	.item-amount-wrapper {
		display: flex;
		align-items: center;
		background: #1f2937;
		border: 1px solid #374151;
		border-radius: 0.375rem;
		padding: 0 0.5rem;
	}

	.currency {
		color: #9ca3af;
	}

	.item-amount {
		width: 80px;
		background: transparent;
		border: none;
		padding: 0.5rem 0.25rem;
		color: #f9fafb;
		font-size: 0.875rem;
		text-align: right;
	}

	.item-amount:focus {
		outline: none;
	}

	.item-meta {
		display: flex;
		align-items: center;
		gap: 0.5rem;
	}

	.confidence {
		font-size: 0.75rem;
		padding: 0.25rem 0.5rem;
		border-radius: 0.25rem;
	}

	.confidence.high {
		background: #065f46;
		color: #34d399;
	}

	.confidence.medium {
		background: #78350f;
		color: #fbbf24;
	}

	.confidence.low {
		background: #7f1d1d;
		color: #f87171;
	}

	.remove-btn {
		width: 1.75rem;
		height: 1.75rem;
		border-radius: 50%;
		border: none;
		background: #374151;
		color: #9ca3af;
		cursor: pointer;
		display: flex;
		align-items: center;
		justify-content: center;
		transition: all 0.2s;
	}

	.remove-btn:hover:not(:disabled) {
		background: #ef4444;
		color: white;
	}

	.remove-btn:disabled {
		opacity: 0.5;
		cursor: not-allowed;
	}

	.total {
		display: flex;
		justify-content: space-between;
		align-items: center;
		padding: 1rem;
		background: #111827;
		border-radius: 0.5rem;
		margin-bottom: 1rem;
	}

	.total-amount {
		font-size: 1.25rem;
		font-weight: 600;
		color: #60a5fa;
	}

	.actions {
		display: flex;
		gap: 0.75rem;
		justify-content: flex-end;
	}

	.btn-cancel,
	.btn-confirm {
		padding: 0.75rem 1.5rem;
		border-radius: 0.5rem;
		border: none;
		font-size: 0.875rem;
		cursor: pointer;
		transition: all 0.2s;
	}

	.btn-cancel {
		background: #374151;
		color: #d1d5db;
	}

	.btn-cancel:hover:not(:disabled) {
		background: #4b5563;
	}

	.btn-confirm {
		background: #2563eb;
		color: white;
	}

	.btn-confirm:hover:not(:disabled) {
		background: #1d4ed8;
	}

	.btn-cancel:disabled,
	.btn-confirm:disabled {
		opacity: 0.5;
		cursor: not-allowed;
	}
</style>
