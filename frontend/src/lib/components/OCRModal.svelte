<script lang="ts">
	import type { OCRItem, OCRResult } from '$lib/api/ocr';
	import { apiClient } from '$lib/api';
	import { ImageUpload, OCRPreview, LoadingSpinner } from '$lib/components';

	interface Props {
		isOpen: boolean;
		billId: string;
		payerId: string;
		onClose: () => void;
		onSuccess: () => void;
	}

	let { isOpen = $bindable(false), billId, payerId, onClose, onSuccess }: Props = $props();

	// 狀態
	type Stage = 'upload' | 'processing' | 'preview' | 'error';
	let stage = $state<Stage>('upload');
	let selectedFile = $state<File | null>(null);
	let ocrResult = $state<OCRResult | null>(null);
	let errorMessage = $state<string | null>(null);
	let isSubmitting = $state(false);

	// 重置狀態
	function resetState() {
		stage = 'upload';
		selectedFile = null;
		ocrResult = null;
		errorMessage = null;
		isSubmitting = false;
	}

	// 當 modal 開啟時重置
	$effect(() => {
		if (isOpen) {
			resetState();
		}
	});

	async function handleFileSelect(file: File) {
		selectedFile = file;
		stage = 'processing';
		errorMessage = null;

		try {
			const result = await apiClient.ocrPreview(file);
			ocrResult = result;
			stage = 'preview';
		} catch (error) {
			console.error('OCR 處理失敗:', error);
			errorMessage = error instanceof Error ? error.message : '辨識失敗，請重試';
			stage = 'error';
		}
	}

	async function handleConfirm(items: OCRItem[]) {
		if (!billId || items.length === 0) return;

		isSubmitting = true;
		try {
			// 逐一建立項目
			for (const item of items) {
				await apiClient.createItem(billId, {
					name: item.name,
					amount: item.amount,
					payer_id: payerId,
					split_method: 'equal',
					participants: [] // API 會使用帳單參與者
				});
			}
			onSuccess();
			handleClose();
		} catch (error) {
			console.error('新增項目失敗:', error);
			errorMessage = error instanceof Error ? error.message : '新增失敗，請重試';
		} finally {
			isSubmitting = false;
		}
	}

	function handleClose() {
		isOpen = false;
		onClose();
	}

	function handleRetry() {
		stage = 'upload';
		errorMessage = null;
	}
</script>

{#if isOpen}
	<!-- svelte-ignore a11y_no_noninteractive_element_interactions -->
	<!-- svelte-ignore a11y_interactive_supports_focus -->
	<div class="modal-overlay" role="dialog" onclick={handleClose} onkeydown={() => {}}>
		<!-- svelte-ignore a11y_no_static_element_interactions -->
		<div class="modal-content" onclick={(e) => e.stopPropagation()} onkeydown={() => {}}>
			<div class="modal-header">
				<h2>📷 掃描收據</h2>
				<button type="button" class="close-btn" onclick={handleClose} aria-label="關閉"> ✕ </button>
			</div>

			<div class="modal-body">
				{#if stage === 'upload'}
					<ImageUpload onFileSelect={handleFileSelect} />
				{:else if stage === 'processing'}
					<div class="processing-state">
						<LoadingSpinner size="lg" />
						<p>正在辨識收據內容...</p>
						<p class="hint">這可能需要幾秒鐘</p>
					</div>
				{:else if stage === 'preview' && ocrResult}
					<OCRPreview
						result={ocrResult}
						onConfirm={handleConfirm}
						onCancel={handleClose}
						{isSubmitting}
					/>
				{:else if stage === 'error'}
					<div class="error-state">
						<div class="error-icon">❌</div>
						<p class="error-message">{errorMessage}</p>
						<button type="button" class="btn-retry" onclick={handleRetry}> 重新上傳 </button>
					</div>
				{/if}
			</div>
		</div>
	</div>
{/if}

<style>
	.modal-overlay {
		position: fixed;
		top: 0;
		left: 0;
		right: 0;
		bottom: 0;
		background: rgba(0, 0, 0, 0.75);
		display: flex;
		align-items: center;
		justify-content: center;
		z-index: 1000;
		padding: 1rem;
	}

	.modal-content {
		background: #111827;
		border-radius: 1rem;
		width: 100%;
		max-width: 600px;
		max-height: 90vh;
		overflow-y: auto;
	}

	.modal-header {
		display: flex;
		justify-content: space-between;
		align-items: center;
		padding: 1.5rem;
		border-bottom: 1px solid #374151;
	}

	.modal-header h2 {
		margin: 0;
		color: #f9fafb;
		font-size: 1.25rem;
	}

	.close-btn {
		width: 2rem;
		height: 2rem;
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

	.close-btn:hover {
		background: #4b5563;
		color: #f9fafb;
	}

	.modal-body {
		padding: 1.5rem;
	}

	.processing-state {
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 1rem;
		padding: 3rem 1rem;
		text-align: center;
	}

	.processing-state p {
		color: #d1d5db;
		margin: 0;
	}

	.processing-state .hint {
		color: #6b7280;
		font-size: 0.875rem;
	}

	.error-state {
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 1rem;
		padding: 3rem 1rem;
		text-align: center;
	}

	.error-icon {
		font-size: 3rem;
	}

	.error-message {
		color: #f87171;
		margin: 0;
	}

	.btn-retry {
		padding: 0.75rem 1.5rem;
		border-radius: 0.5rem;
		border: none;
		background: #2563eb;
		color: white;
		cursor: pointer;
		transition: background 0.2s;
	}

	.btn-retry:hover {
		background: #1d4ed8;
	}
</style>
