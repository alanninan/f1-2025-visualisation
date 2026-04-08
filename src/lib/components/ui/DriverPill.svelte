<script lang="ts">
  import { getTeamColor } from '$lib/data/index.svelte.js';
  interface Props { code: string; team: string; name?: string; }
  let { code, team, name }: Props = $props();
  const color = $derived(getTeamColor(team));
</script>

<span class="pill">
  <span class="dot" style="background:{color}"></span>
  <span class="code">{name ?? code}</span>
</span>

<style>
  .pill {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    background: var(--bg-tertiary);
    border: 1px solid var(--border);
    border-radius: 100px;
    padding: 3px 9px 3px 6px;
    font-size: 12px;
    font-weight: 500;
    color: var(--text-primary);
    white-space: nowrap;
  }
  .dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    flex-shrink: 0;
  }
  .code {
    font-family: var(--font-display);
    letter-spacing: 0.02em;
  }
</style>
