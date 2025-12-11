<script lang="ts">
	interface Props {
		message: string;
		title?: string;
		onClose?: () => void;
	}

	let { message, title = '錯誤', onClose }: Props = $props();
</script>

<aside class="alert preset-filled-error-500">
	<div class="flex w-full items-start gap-3">
		<svg class="h-6 w-6 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
			<path
				stroke-linecap="round"
				stroke-linejoin="round"
				stroke-width="2"
				d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
			/>
		</svg>
		<div class="flex-1">
			<h4 class="mb-1 font-semibold">{title}</h4>
			<p>{message}</p>
		</div>
		{#if onClose}
			<button onclick={onClose} class="shrink-0 hover:opacity-70" aria-label="關閉">
				<svg class="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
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
</aside>
