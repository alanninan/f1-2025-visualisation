<script lang="ts">
  import type { Snippet } from 'svelte';
  interface Props {
    title: string;
    subtitle?: string;
    controls?: Snippet;
    children?: Snippet;
    full?: boolean;
    noPad?: boolean;
  }
  let { title, subtitle, controls, children, full = false, noPad = false }: Props = $props();
</script>

<section class="section" class:full>
  <div class="header">
    <div class="titles">
      <h3 class="title">{title}</h3>
      {#if subtitle}<p class="subtitle">{subtitle}</p>{/if}
    </div>
    {#if controls}
      <div class="controls">{@render controls()}</div>
    {/if}
  </div>
  <div class="body" class:no-pad={noPad}>
    {@render children?.()}
  </div>
</section>

<style>
  /* Editorial section — no card background, red left-rule as column marker */
  .section { width: 100%; }

  .header {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 16px;
    padding: 0 0 12px 14px;
    border-left: 3px solid var(--accent);
    border-bottom: 1px solid var(--border);
    margin-bottom: 0;
  }

  .titles { flex: 1; }

  .title {
    font-family: var(--font-body);
    font-size: 10px;
    font-weight: 700;
    color: var(--text-secondary);
    letter-spacing: 0.12em;
    text-transform: uppercase;
    line-height: 1;
    padding-top: 2px;
  }

  .subtitle {
    font-family: var(--font-body);
    font-size: 11px;
    color: var(--text-muted);
    margin-top: 4px;
    letter-spacing: 0.01em;
  }

  .controls {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-shrink: 0;
  }

  .body { padding: 16px 0 4px; }
  .body.no-pad { padding: 0; }
</style>
