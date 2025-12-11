<script lang="ts">
	interface Props {
		onFileSelect: (file: File) => void;
		accept?: string;
		maxSizeMB?: number;
		disabled?: boolean;
	}

	let {
		onFileSelect,
		accept = 'image/jpeg,image/png,image/webp',
		maxSizeMB = 10,
		disabled = false
	}: Props = $props();

	let isDragging = $state(false);
	let error = $state<string | null>(null);
	let previewUrl = $state<string | null>(null);
	let fileInputRef: HTMLInputElement;

	const maxSizeBytes = maxSizeMB * 1024 * 1024;

	function validateFile(file: File): boolean {
		error = null;

		// 驗證檔案類型
		const validTypes = accept.split(',').map((t) => t.trim());
		if (!validTypes.some((type) => file.type.match(type.replace('*', '.*')))) {
			error = '不支援的檔案格式';
			return false;
		}

		// 驗證檔案大小
		if (file.size > maxSizeBytes) {
			error = `檔案過大，最大限制 ${maxSizeMB}MB`;
			return false;
		}

		return true;
	}

	function handleFile(file: File) {
		if (!validateFile(file)) return;

		// 建立預覽
		if (previewUrl) {
			URL.revokeObjectURL(previewUrl);
		}
		previewUrl = URL.createObjectURL(file);

		onFileSelect(file);
	}

	function handleDrop(e: DragEvent) {
		e.preventDefault();
		isDragging = false;

		const file = e.dataTransfer?.files[0];
		if (file) {
			handleFile(file);
		}
	}

	function handleDragOver(e: DragEvent) {
		e.preventDefault();
		isDragging = true;
	}

	function handleDragLeave() {
		isDragging = false;
	}

	function handleInputChange(e: Event) {
		const input = e.target as HTMLInputElement;
		const file = input.files?.[0];
		if (file) {
			handleFile(file);
		}
	}

	function openFileDialog() {
		if (!disabled) {
			fileInputRef?.click();
		}
	}

	function clearPreview() {
		if (previewUrl) {
			URL.revokeObjectURL(previewUrl);
			previewUrl = null;
		}
		error = null;
		if (fileInputRef) {
			fileInputRef.value = '';
		}
	}

	// 清理 URL
	$effect(() => {
		return () => {
			if (previewUrl) {
				URL.revokeObjectURL(previewUrl);
			}
		};
	});
</script>

<div class="image-upload-container">
	<!-- 隱藏的檔案輸入 -->
	<input
		bind:this={fileInputRef}
		type="file"
		{accept}
		capture="environment"
		onchange={handleInputChange}
		{disabled}
		class="hidden-input"
	/>

	<!-- 拖放區域 -->
	<div
		class="drop-zone"
		class:dragging={isDragging}
		class:disabled
		class:has-preview={!!previewUrl}
		role="button"
		tabindex="0"
		ondrop={handleDrop}
		ondragover={handleDragOver}
		ondragleave={handleDragLeave}
		onclick={openFileDialog}
		onkeypress={(e) => e.key === 'Enter' && openFileDialog()}
	>
		{#if previewUrl}
			<div class="preview-container">
				<img src={previewUrl} alt="預覽" class="preview-image" />
				<button
					type="button"
					class="clear-btn"
					onclick={(e) => {
						e.stopPropagation();
						clearPreview();
					}}
				>
					✕
				</button>
			</div>
		{:else}
			<div class="upload-prompt">
				<div class="upload-icon">📷</div>
				<p class="upload-text">拖放圖片或點擊上傳</p>
				<p class="upload-hint">支援 JPG、PNG、WebP，最大 {maxSizeMB}MB</p>
			</div>
		{/if}
	</div>

	<!-- 錯誤訊息 -->
	{#if error}
		<div class="error-message">{error}</div>
	{/if}
</div>

<style>
	.image-upload-container {
		width: 100%;
	}

	.hidden-input {
		display: none;
	}

	.drop-zone {
		border: 2px dashed #4b5563;
		border-radius: 0.75rem;
		padding: 2rem;
		text-align: center;
		cursor: pointer;
		transition: all 0.2s ease;
		background: #1f2937;
		min-height: 200px;
		display: flex;
		align-items: center;
		justify-content: center;
	}

	.drop-zone:hover:not(.disabled) {
		border-color: #60a5fa;
		background: #1e3a5f;
	}

	.drop-zone.dragging {
		border-color: #60a5fa;
		background: #1e3a5f;
		border-style: solid;
	}

	.drop-zone.disabled {
		opacity: 0.5;
		cursor: not-allowed;
	}

	.drop-zone.has-preview {
		padding: 0.5rem;
	}

	.upload-prompt {
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 0.5rem;
	}

	.upload-icon {
		font-size: 3rem;
	}

	.upload-text {
		color: #9ca3af;
		font-size: 1rem;
	}

	.upload-hint {
		color: #6b7280;
		font-size: 0.875rem;
	}

	.preview-container {
		position: relative;
		width: 100%;
		max-height: 300px;
	}

	.preview-image {
		width: 100%;
		max-height: 300px;
		object-fit: contain;
		border-radius: 0.5rem;
	}

	.clear-btn {
		position: absolute;
		top: 0.5rem;
		right: 0.5rem;
		width: 2rem;
		height: 2rem;
		border-radius: 50%;
		border: none;
		background: rgba(239, 68, 68, 0.9);
		color: white;
		cursor: pointer;
		font-size: 1rem;
		display: flex;
		align-items: center;
		justify-content: center;
		transition: background 0.2s;
	}

	.clear-btn:hover {
		background: #dc2626;
	}

	.error-message {
		color: #ef4444;
		font-size: 0.875rem;
		margin-top: 0.5rem;
		text-align: center;
	}
</style>
