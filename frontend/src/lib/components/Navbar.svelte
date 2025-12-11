<script lang="ts">
	import { goto } from '$app/navigation';
	import { isAuthenticated, getCurrentUser, logout } from '$lib/stores/auth.svelte';

	let isMenuOpen = $state(false);

	const user = $derived(getCurrentUser());

	function toggleMenu() {
		isMenuOpen = !isMenuOpen;
	}

	function handleLogout() {
		logout();
		goto('/login');
	}
</script>

<nav class="border-b border-surface-200 bg-surface-50 dark:border-surface-800 dark:bg-surface-900">
	<div class="container mx-auto px-4">
		<div class="flex h-16 items-center justify-between">
			<!-- Logo -->
			<a href="/" class="flex items-center gap-2">
				<svg class="h-8 w-8 text-primary-500" fill="currentColor" viewBox="0 0 24 24">
					<path
						d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm0 18c-4.41 0-8-3.59-8-8s3.59-8 8-8 8 3.59 8 8-3.59 8-8 8zm.31-8.86c-1.77-.45-2.34-.94-2.34-1.67 0-.84.79-1.43 2.1-1.43 1.38 0 1.9.66 1.94 1.64h1.71c-.05-1.34-.87-2.57-2.49-2.97V5H10.9v1.69c-1.51.32-2.72 1.3-2.72 2.81 0 1.79 1.49 2.69 3.66 3.21 1.95.46 2.34 1.15 2.34 1.87 0 .53-.39 1.39-2.1 1.39-1.6 0-2.23-.72-2.32-1.64H8.04c.1 1.7 1.36 2.66 2.86 2.97V19h2.34v-1.67c1.52-.29 2.72-1.16 2.73-2.77-.01-2.2-1.9-2.96-3.66-3.42z"
					/>
				</svg>
				<span class="text-xl font-bold">FlowPay</span>
			</a>

			<!-- Desktop Navigation -->
			{#if isAuthenticated()}
				<div class="hidden items-center gap-6 md:flex">
					<a href="/" class="text-surface-600 hover:text-primary-500 dark:text-surface-300">
						儀表板
					</a>
					<a href="/bills" class="text-surface-600 hover:text-primary-500 dark:text-surface-300">
						帳單列表
					</a>
					<a href="/bills/new" class="btn preset-filled-primary-500 btn-sm"> 建立帳單 </a>

					<!-- User Menu -->
					<div class="flex items-center gap-3">
						{#if user}
							<img
								src={`https://cdn.discordapp.com/avatars/${user.discord_id}/${user.avatar}.png`}
								alt={user.username}
								class="h-8 w-8 rounded-full"
							/>
							<span class="text-sm text-surface-600 dark:text-surface-300">
								{user.username}
							</span>
						{/if}
						<button onclick={handleLogout} class="btn preset-tonal-error btn-sm"> 登出 </button>
					</div>
				</div>
			{/if}

			<!-- Mobile Menu Button -->
			{#if isAuthenticated()}
				<button
					onclick={toggleMenu}
					class="btn preset-tonal-surface btn-sm md:hidden"
					aria-label="Toggle menu"
				>
					<svg class="h-6 w-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						{#if isMenuOpen}
							<path
								stroke-linecap="round"
								stroke-linejoin="round"
								stroke-width="2"
								d="M6 18L18 6M6 6l12 12"
							/>
						{:else}
							<path
								stroke-linecap="round"
								stroke-linejoin="round"
								stroke-width="2"
								d="M4 6h16M4 12h16M4 18h16"
							/>
						{/if}
					</svg>
				</button>
			{/if}
		</div>

		<!-- Mobile Menu -->
		{#if isAuthenticated() && isMenuOpen}
			<div class="space-y-2 pb-4 md:hidden">
				<!-- User Info -->
				{#if user}
					<div class="flex items-center gap-3 rounded-lg bg-surface-100 p-3 dark:bg-surface-800">
						<img
							src={`https://cdn.discordapp.com/avatars/${user.discord_id}/${user.avatar}.png`}
							alt={user.username}
							class="h-10 w-10 rounded-full"
						/>
						<div>
							<p class="font-medium">{user.username}</p>
							<p class="text-xs text-surface-500">ID: {user.id}</p>
						</div>
					</div>
				{/if}

				<!-- Navigation Links -->
				<a
					href="/"
					class="block rounded-lg px-4 py-2 text-surface-600 hover:bg-surface-100 dark:text-surface-300 dark:hover:bg-surface-800"
				>
					儀表板
				</a>
				<a
					href="/bills"
					class="block rounded-lg px-4 py-2 text-surface-600 hover:bg-surface-100 dark:text-surface-300 dark:hover:bg-surface-800"
				>
					帳單列表
				</a>
				<a href="/bills/new" class="btn block preset-filled-primary-500 px-4 py-2 text-center">
					建立帳單
				</a>
				<button
					onclick={handleLogout}
					class="w-full rounded-lg px-4 py-2 text-left text-error-500 hover:bg-error-50 dark:hover:bg-error-950"
				>
					登出
				</button>
			</div>
		{/if}
	</div>
</nav>
