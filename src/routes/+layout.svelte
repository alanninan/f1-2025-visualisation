<script lang="ts">
  import '../app.css';
  import Navbar from '$lib/components/ui/Navbar.svelte';
  import { loadEagerData, loadLapTimes, store } from '$lib/data/index.svelte.js';
  import { onMount } from 'svelte';
  import type { Snippet } from 'svelte';

  interface Props { children: Snippet }
  let { children }: Props = $props();

  onMount(async () => {
    await loadEagerData();
    // Background-load lap times after eager data is ready
    loadLapTimes();
  });
</script>

<Navbar />

<main class="page-content">
  {#if store.loaded}
    {@render children()}
  {:else}
    <div class="loading">
      <div class="spinner"></div>
      <p>Loading season data…</p>
    </div>
  {/if}
</main>

<style>
  .loading {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    height: calc(100vh - 56px);
    gap: 16px;
    color: var(--text-muted);
    font-size: 14px;
  }

  .spinner {
    width: 24px;
    height: 24px;
    border: 2px solid var(--border);
    border-top-color: var(--accent);
    border-radius: 50%;
    animation: spin 700ms linear infinite;
  }

  @keyframes spin { to { transform: rotate(360deg); } }
</style>
