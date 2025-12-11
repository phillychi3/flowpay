<script lang="ts">
	import { onMount } from 'svelte';
	import { goto } from '$app/navigation';
	import { page } from '$app/stores';
	import { handleCallback } from '$lib/api/auth';
	import { login } from '$lib/stores/auth.svelte';

	let status = $state<'loading' | 'success' | 'error'>('loading');
	let errorMessage = $state('');

	onMount(async () => {
		const code = $page.url.searchParams.get('code');
		const error = $page.url.searchParams.get('error');

		if (error) {
			status = 'error';
			errorMessage = error === 'access_denied' ? '登入失敗：使用者取消授權' : `登入失敗：${error}`;
			return;
		}

		if (!code) {
			status = 'error';
			errorMessage = '無效的回調請求';
			return;
		}

		try {
			const data = await handleCallback(code);

			login(data.access_token, data.user);

			status = 'success';

			const redirectTo = sessionStorage.getItem('auth_redirect') || '/';
			sessionStorage.removeItem('auth_redirect');

			setTimeout(() => {
				goto(redirectTo);
			}, 1000);
		} catch (err) {
			status = 'error';
			errorMessage = err instanceof Error ? err.message : '登入失敗，請稍後再試';
		}
	});
</script>

<svelte:head>
	<title>登入處理中 - FlowPay</title>
</svelte:head>

<div
	class="flex min-h-screen items-center justify-center bg-linear-to-br from-blue-50 to-indigo-100 px-4"
>
	<div class="w-full max-w-md rounded-2xl bg-white p-8 text-center shadow-xl">
		{#if status === 'loading'}
			<div class="mb-6">
				<div
					class="inline-block h-16 w-16 animate-spin rounded-full border-4 border-indigo-600 border-t-transparent"
				></div>
			</div>
			<h2 class="mb-2 text-2xl font-bold text-gray-800">登入處理中...</h2>
			<p class="text-gray-600">請稍候，正在驗證您的身份</p>
		{:else if status === 'success'}
			<div class="mb-6">
				<svg
					class="inline-block h-16 w-16 text-green-500"
					fill="none"
					stroke="currentColor"
					viewBox="0 0 24 24"
				>
					<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"
					></path>
				</svg>
			</div>
			<h2 class="mb-2 text-2xl font-bold text-gray-800">登入成功！</h2>
			<p class="text-gray-600">正在導向首頁...</p>
		{:else if status === 'error'}
			<div class="mb-6">
				<svg
					class="inline-block h-16 w-16 text-red-500"
					fill="none"
					stroke="currentColor"
					viewBox="0 0 24 24"
				>
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M6 18L18 6M6 6l12 12"
					></path>
				</svg>
			</div>
			<h2 class="mb-4 text-2xl font-bold text-gray-800">登入失敗</h2>
			<div class="mb-6 rounded-lg border border-red-200 bg-red-50 p-4">
				<p class="text-sm text-red-700">{errorMessage}</p>
			</div>
			<a
				href="/login"
				class="inline-block rounded-lg bg-indigo-600 px-6 py-3 font-semibold text-white transition-colors duration-200 hover:bg-indigo-700"
			>
				返回登入頁面
			</a>
		{/if}
	</div>
</div>
