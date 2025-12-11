<script lang="ts">
	import { onMount } from 'svelte';
	import '../app.css';
	import favicon from '$lib/assets/favicon.svg';
	import { initAuth, isAuthenticated } from '$lib/stores/auth.svelte';
	import { Navbar } from '$lib/components';

	let { children } = $props();

	onMount(() => {
		initAuth();
	});
</script>

<svelte:head>
	<link rel="icon" href={favicon} />
</svelte:head>

<div class="flex min-h-screen flex-col">
	{#if isAuthenticated()}
		<Navbar />
	{/if}

	<main class="flex-1">
		{@render children()}
	</main>
</div>
