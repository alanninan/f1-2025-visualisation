<script lang="ts">
  interface Props {
    x: number;
    y: number;
    visible: boolean;
    children?: import('svelte').Snippet;
  }
  let { x, y, visible, children }: Props = $props();

  // Offset so tooltip doesn't overlap the cursor
  const OFFSET_X = 14;
  const OFFSET_Y = -12;
</script>

{#if visible}
  <div
    class="tooltip"
    style="left:{x + OFFSET_X}px; top:{y + OFFSET_Y}px"
  >
    {@render children?.()}
  </div>
{/if}

<style>
  .tooltip {
    position: fixed;
    z-index: 200;
    background: rgba(22, 25, 35, 0.96);
    border: 1px solid var(--border-hover);
    border-radius: 0;
    padding: 10px 14px;
    font-size: 12px;
    color: var(--text-primary);
    pointer-events: none;
    backdrop-filter: blur(8px);
    -webkit-backdrop-filter: blur(8px);
    box-shadow: 0 4px 24px rgba(0,0,0,.5);
    animation: tooltipIn 120ms cubic-bezier(.2,0,.2,1) both;
    max-width: 240px;
    white-space: normal;
  }

  @keyframes tooltipIn {
    from { opacity: 0; transform: scale(.94) translateY(4px); }
    to   { opacity: 1; transform: scale(1)   translateY(0); }
  }
</style>
