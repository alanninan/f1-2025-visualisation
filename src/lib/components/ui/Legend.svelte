<script lang="ts">
  interface Item { label: string; color: string; dashed?: boolean }
  interface Props { items: Item[]; }
  let { items }: Props = $props();
</script>

<div class="legend">
  {#each items as item}
    <div class="item">
      <svg width="20" height="10" viewBox="0 0 20 10">
        <line
          x1="0" y1="5" x2="20" y2="5"
          stroke={item.color}
          stroke-width="2"
          stroke-dasharray={item.dashed ? '4 2' : 'none'}
          stroke-linecap="round"
        />
      </svg>
      <span>{item.label}</span>
    </div>
  {/each}
</div>

<style>
  .legend {
    display: flex;
    flex-wrap: wrap;
    gap: 4px 12px;
  }

  .item {
    display: flex;
    align-items: center;
    gap: 5px;
    font-size: 11.5px;
    color: var(--text-secondary);
  }
</style>
