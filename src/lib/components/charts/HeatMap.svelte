<script lang="ts">
  import * as d3 from 'd3';
  import Tooltip from '$lib/components/ui/Tooltip.svelte';

  interface Cell {
    row: string;
    col: string | number;
    value: number;
    color: string; // base team color — alpha will encode magnitude
    label?: string;
  }

  interface Props {
    cells: Cell[];
    rows: string[];
    cols: (string | number)[];
    height?: number;
    colLabel?: string;
    rowLabel?: string;
    valueFormat?: (v: number) => string;
  }

  let {
    cells,
    rows,
    cols,
    height = 320,
    colLabel = '',
    rowLabel = '',
    valueFormat = String,
  }: Props = $props();

  const M = { top: 24, right: 16, bottom: 40, left: 100 };
  let containerEl: HTMLDivElement;
  let containerWidth = $state(800);
  let tooltipVisible = $state(false);
  let tooltipX = $state(0);
  let tooltipY = $state(0);
  let hovered = $state<Cell | null>(null);

  $effect(() => {
    const ro = new ResizeObserver(e => { containerWidth = e[0].contentRect.width || 800; });
    if (containerEl) ro.observe(containerEl);
    return () => ro.disconnect();
  });

  const innerW = $derived(containerWidth - M.left - M.right);
  const innerH = $derived(height - M.top - M.bottom);

  const xScale = $derived(
    d3.scaleBand().domain(cols.map(String)).range([0, innerW]).padding(0.05)
  );
  const yScale = $derived(
    d3.scaleBand().domain(rows).range([0, innerH]).padding(0.08)
  );

  const maxVal = $derived(Math.max(...cells.map(c => c.value), 1));

  function cellOpacity(value: number): number {
    return 0.08 + (value / maxVal) * 0.85;
  }
</script>

<div bind:this={containerEl}>
  <svg
    viewBox="0 0 {containerWidth} {height}"
    width={containerWidth}
    {height}
    onmouseleave={() => { hovered = null; tooltipVisible = false; }}
    role="img"
  >
    <g transform="translate({M.left},{M.top})">
      <!-- Row labels -->
      {#each rows as row}
        <text
          x={-8} y={(yScale(row) ?? 0) + yScale.bandwidth() / 2}
          text-anchor="end" dominant-baseline="middle"
          font-size="11" fill={hovered?.row === row ? 'var(--text-primary)' : 'var(--text-secondary)'}
          font-family="'Barlow Condensed',sans-serif" font-weight="500"
          style="transition:fill 100ms"
        >{row}</text>
      {/each}

      <!-- Column labels -->
      {#each cols as col}
        <text
          x={(xScale(String(col)) ?? 0) + xScale.bandwidth() / 2}
          y={-8}
          text-anchor="middle"
          font-size="9.5"
          fill="var(--axis-color)"
          font-family="'Plus Jakarta Sans',sans-serif"
        >{col}</text>
      {/each}

      <!-- Cells -->
      {#each cells as cell (`${cell.row}-${cell.col}`)}
        <rect
          x={xScale(String(cell.col)) ?? 0}
          y={yScale(cell.row) ?? 0}
          width={xScale.bandwidth()}
          height={yScale.bandwidth()}
          fill={cell.color}
          fill-opacity={hovered ? (hovered.row === cell.row && hovered.col === cell.col ? cellOpacity(cell.value) : cellOpacity(cell.value) * 0.35) : cellOpacity(cell.value)}
          rx={2}
          style="transition: fill-opacity 120ms; cursor:default"
          onmouseenter={(e) => { hovered = cell; tooltipX = e.clientX; tooltipY = e.clientY; tooltipVisible = true; }}
          onmousemove={(e) => { tooltipX = e.clientX; tooltipY = e.clientY; }}
          role="presentation"
        />
      {/each}

      {#if colLabel}
        <text x={innerW / 2} y={innerH + 32} text-anchor="middle"
          font-size="11" fill="var(--text-muted)" font-family="'Plus Jakarta Sans',sans-serif">
          {colLabel}
        </text>
      {/if}
    </g>
  </svg>
</div>

<Tooltip x={tooltipX} y={tooltipY} visible={tooltipVisible}>
  {#snippet children()}
    {#if hovered}
      <div style="display:flex;align-items:center;gap:7px;margin-bottom:4px">
        <span style="width:8px;height:8px;border-radius:50%;background:{hovered.color}"></span>
        <span style="font-weight:600">{hovered.row}</span>
      </div>
      <div style="font-size:11.5px;color:var(--text-secondary)">
        Round {hovered.col}: <strong style="color:var(--text-primary)">{valueFormat(hovered.value)}</strong>
      </div>
    {/if}
  {/snippet}
</Tooltip>
