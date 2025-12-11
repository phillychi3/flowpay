<script lang="ts">
	interface Props {
		size?: 'sm' | 'md' | 'lg';
		message?: string;
	}

	let { size = 'md', message }: Props = $props();

	const sizeClasses = {
		sm: 'w-6 h-6 border-2',
		md: 'w-12 h-12 border-2',
		lg: 'w-16 h-16 border-4'
	};
</script>

<div class="flex flex-col items-center justify-center gap-4">
	<div
		class="animate-spin rounded-full border-primary-500 border-t-transparent {sizeClasses[size]}"
		role="status"
		aria-label="載入中"
	></div>
	{#if message}
		<p class="text-sm text-surface-600 dark:text-surface-300">{message}</p>
	{/if}
</div>
