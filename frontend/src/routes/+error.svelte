<script lang="ts">
	import { page } from '$app/stores';
	import { goto } from '$app/navigation';

	const statusCode = $derived($page.status);
	const errorMessage = $derived($page.error?.message || '發生未知錯誤');

	const title = $derived(
		statusCode === 404
			? '找不到頁面'
			: statusCode === 403
				? '沒有權限'
				: statusCode === 500
					? '伺服器錯誤'
					: `錯誤 ${statusCode}`
	);

	const description = $derived(
		statusCode === 404
			? '您正在尋找的頁面不存在,請確認網址是否正確'
			: statusCode === 403
				? '您沒有權限存取此頁面,請確認您已登入並有相應權限'
				: statusCode === 500
					? '伺服器發生錯誤,請稍後再試或聯繫管理員'
					: '發生錯誤,請稍後再試'
	);

	function handleGoHome() {
		goto('/bills');
	}

	function handleGoBack() {
		window.history.back();
	}
</script>

<div class="container mx-auto flex min-h-screen items-center justify-center p-4 md:p-8">
	<div class="max-w-2xl card preset-outlined-surface-200-800 p-12 text-center">
		<!-- Error Icon -->
		<div class="mb-6">
			{#if statusCode === 404}
				<svg
					class="mx-auto h-24 w-24 text-warning-500"
					fill="none"
					stroke="currentColor"
					viewBox="0 0 24 24"
				>
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M9.172 16.172a4 4 0 015.656 0M9 10h.01M15 10h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
					/>
				</svg>
			{:else if statusCode === 403}
				<svg
					class="mx-auto h-24 w-24 text-error-500"
					fill="none"
					stroke="currentColor"
					viewBox="0 0 24 24"
				>
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z"
					/>
				</svg>
			{:else}
				<svg
					class="mx-auto h-24 w-24 text-error-500"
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
			{/if}
		</div>

		<!-- Error Status -->
		<div class="mb-4 text-6xl font-bold text-primary-500">{statusCode}</div>

		<!-- Error Title -->
		<h1 class="mb-4 h1">{title}</h1>

		<!-- Error Description -->
		<p class="mb-2 text-surface-600 dark:text-surface-300">{description}</p>

		<!-- Error Message (if available) -->
		{#if errorMessage && errorMessage !== '發生未知錯誤'}
			<div
				class="mt-4 rounded-lg border border-error-500/20 bg-error-500/10 p-4 text-sm text-error-500"
			>
				<p class="font-mono">{errorMessage}</p>
			</div>
		{/if}

		<!-- Action Buttons -->
		<div class="mt-8 flex flex-col justify-center gap-4 sm:flex-row">
			<button onclick={handleGoBack} class="btn preset-tonal-surface">
				<svg class="mr-2 h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M10 19l-7-7m0 0l7-7m-7 7h18"
					/>
				</svg>
				返回上一頁
			</button>
			<button onclick={handleGoHome} class="btn preset-filled-primary-500">
				<svg class="mr-2 h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M3 12l2-2m0 0l7-7 7 7M5 10v10a1 1 0 001 1h3m10-11l2 2m-2-2v10a1 1 0 01-1 1h-3m-6 0a1 1 0 001-1v-4a1 1 0 011-1h2a1 1 0 011 1v4a1 1 0 001 1m-6 0h6"
					/>
				</svg>
				回到首頁
			</button>
		</div>
	</div>
</div>
