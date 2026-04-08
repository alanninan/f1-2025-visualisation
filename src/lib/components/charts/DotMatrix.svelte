<script lang="ts">
  import Tooltip from '$lib/components/ui/Tooltip.svelte';
  import type { Race } from '$lib/data/index.svelte.js';

  interface DotCell {
    round: number;
    driver: string;
    team: string;
    color: string;
    isSprint: boolean;
    raceName: string;
  }

  interface Props {
    cells: DotCell[];
    races: Race[];
    drivers: string[]; // unique winning drivers, y-axis
    height?: number;
  }

  let { cells, races, drivers, height = 280 }: Props = $props();

  const M = { top: 24, right: 16, bottom: 40, left: 88 };
  let containerEl: HTMLDivElement;
  let containerWidth = $state(800);
  let tooltipVisible = $state(false);
  let tooltipX = $state(0);
  let tooltipY = $state(0);
  let hovered = $state<DotCell | null>(null);

  $effect(() => {
    const ro = new ResizeObserver(e => { containerWidth = e[0].contentRect.width || 800; });
    if (containerEl) ro.observe(containerEl);
    return () => ro.disconnect();
  });

  const innerW = $derived(containerWidth - M.left - M.right);
  const innerH = $derived(height - M.top - M.bottom);

  const colW = $derived(innerW / 24);
  const rowH = $derived(innerH / Math.max(drivers.length, 1));
  const r = $derived(Math.min(colW, rowH) * 0.4);

  const rounds = $derived(races.map(r => r.round));
  const abbrMap = $derived(Object.fromEntries(races.map(r => [r.round, r.country.slice(0, 3).toUpperCase()])));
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
      <!-- Column headers (race abbr) -->
      {#each rounds as rnd, i}
        <text
          x={(i + 0.5) * colW} y={-8}
          text-anchor="middle"
          font-size="8.5"
          fill="var(--axis-color)"
          font-family="'Plus Jakarta Sans',sans-serif"
        >{abbrMap[rnd] ?? rnd}</text>
      {/each}

      <!-- Row labels -->
      {#each drivers as drv, di}
        <text
          x={-8} y={(di + 0.5) * rowH}
          text-anchor="end" dominant-baseline="middle"
          font-size="11.5" fill="var(--text-secondary)"
          font-family="'Barlow Condensed',sans-serif" font-weight="500"
        >{drv}</text>
      {/each}

      <!-- Grid lines -->
      {#each drivers as _, di}
        <line
          x1={0} y1={(di + 1) * rowH}
          x2={innerW} y2={(di + 1) * rowH}
          stroke="var(--grid-line)" stroke-width="0.5"
        />
      {/each}

      <!-- Dots -->
      {#each cells as cell (`${cell.round}-${cell.driver}`)}
        {@const ci = rounds.indexOf(cell.round)}
        {@const di = drivers.indexOf(cell.driver)}
        {#if ci >= 0 && di >= 0}
          <circle
            cx={(ci + 0.5) * colW}
            cy={(di + 0.5) * rowH}
            r={r}
            fill={cell.isSprint ? 'none' : cell.color}
            stroke={cell.color}
            stroke-width={cell.isSprint ? 2 : 0}
            opacity={hovered ? (hovered.round === cell.round && hovered.driver === cell.driver ? 1 : 0.3) : 0.9}
            style="transition: opacity 120ms; cursor:default"
            onmouseenter={(e) => { hovered = cell; tooltipX = e.clientX; tooltipY = e.clientY; tooltipVisible = true; }}
            onmousemove={(e) => { tooltipX = e.clientX; tooltipY = e.clientY; }}
            role="presentation"
          />
        {/if}
      {/each}
    </g>
  </svg>
</div>

<!-- Legend -->
<div class="legend">
  <div class="legend-item">
    <svg width="14" height="14"><circle cx="7" cy="7" r="5" fill="#888" /></svg>
    Race win
  </div>
  <div class="legend-item">
    <svg width="14" height="14"><circle cx="7" cy="7" r="5" fill="none" stroke="#888" stroke-width="2" /></svg>
    Sprint win
  </div>
</div>

<Tooltip x={tooltipX} y={tooltipY} visible={tooltipVisible}>
  {#snippet children()}
    {#if hovered}
      <div style="display:flex;align-items:center;gap:7px;margin-bottom:4px">
        <span style="width:8px;height:8px;border-radius:50%;background:{hovered.color}"></span>
        <span style="font-weight:600">{hovered.driver}</span>
        {#if hovered.isSprint}<span style="color:var(--text-muted);font-size:10px">(Sprint)</span>{/if}
      </div>
      <div style="font-size:11.5px;color:var(--text-secondary)">Rnd {hovered.round} — {hovered.raceName}</div>
      <div style="font-size:11px;color:var(--text-muted)">{hovered.team}</div>
    {/if}
  {/snippet}
</Tooltip>

<style>
  .legend { display:flex; gap:12px; padding:8px 0 0; flex-wrap:wrap; }
  .legend-item { display:flex; align-items:center; gap:5px; font-size:11px; color:var(--text-secondary); }
</style>
