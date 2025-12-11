<script lang="ts">
	import { onMount } from 'svelte';
	import { goto } from '$app/navigation';
	import { page } from '$app/stores';
	import { getLoginUrl } from '$lib/api/auth';
	import { isAuthenticated } from '$lib/stores/auth.svelte';

	let isLoading = $state(false);
	let error = $state('');

	let redirectTo = $state('/');

	onMount(() => {
		const urlParams = new URLSearchParams(window.location.search);
		redirectTo = urlParams.get('redirect') || '/';

		if (isAuthenticated()) {
			goto(redirectTo);
		}
	});

	async function handleLogin() {
		isLoading = true;
		error = '';

		try {
			const authUrl = await getLoginUrl();

			if (redirectTo !== '/') {
				sessionStorage.setItem('auth_redirect', redirectTo);
			}

			window.location.href = authUrl;
		} catch (err) {
			error = err instanceof Error ? err.message : '登入失敗，請稍後再試';
			isLoading = false;
		}
	}
</script>

<svelte:head>
	<title>登入 - FlowPay</title>
</svelte:head>

<div
	class="flex min-h-screen items-center justify-center bg-linear-to-br from-blue-50 to-indigo-100 px-4"
>
	<div class="w-full max-w-md rounded-2xl bg-white p-8 shadow-xl">
		<div class="mb-8 text-center">
			<h1 class="mb-2 text-4xl font-bold text-gray-800">FlowPay</h1>
			<p class="text-gray-600">Discord 智能分帳系統</p>
		</div>

		{#if error}
			<div class="mb-4 rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
				{error}
			</div>
		{/if}

		<button
			onclick={handleLogin}
			disabled={isLoading}
			class="flex w-full items-center justify-center gap-3 rounded-lg bg-indigo-600 px-6 py-4 font-semibold text-white transition-colors duration-200 hover:bg-indigo-700 disabled:bg-gray-400"
		>
			{#if isLoading}
				<div
					class="h-5 w-5 animate-spin rounded-full border-2 border-white border-t-transparent"
				></div>
				<span>連接中...</span>
			{:else}
				<svg class="h-6 w-6" viewBox="0 0 127.14 96.36" fill="currentColor">
					<path
						d="M107.7 8.07A105.15 105.15 0 0 0 81.47 0a72.06 72.06 0 0 0-3.36 6.83 97.68 97.68 0 0 0-29.11 0A72.37 72.37 0 0 0 45.64 0a105.89 105.89 0 0 0-26.25 8.09C2.79 32.65-1.71 56.6.54 80.21a105.73 105.73 0 0 0 32.17 16.15 77.7 77.7 0 0 0 6.89-11.11 68.42 68.42 0 0 1-10.85-5.18c.91-.66 1.8-1.34 2.66-2a75.57 75.57 0 0 0 64.32 0c.87.71 1.76 1.39 2.66 2a68.68 68.68 0 0 1-10.87 5.19 77 77 0 0 0 6.89 11.1 105.25 105.25 0 0 0 32.19-16.14c2.64-27.38-4.51-51.11-18.9-72.15zM42.45 65.69C36.18 65.69 31 60 31 53s5-12.74 11.43-12.74S54 46 53.89 53s-5.05 12.69-11.44 12.69zm42.24 0C78.41 65.69 73.25 60 73.25 53s5-12.74 11.44-12.74S96.23 46 96.12 53s-5.04 12.69-11.43 12.69z"
					/>
				</svg>
				<span>使用 Discord 登入</span>
			{/if}
		</button>

		<p class="mt-6 text-center text-sm text-gray-500">
			點擊登入即表示您同意我們的服務條款和隱私政策
		</p>
	</div>
</div>
