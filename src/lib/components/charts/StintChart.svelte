<script lang="ts">
  import Tooltip from '$lib/components/ui/Tooltip.svelte';

  interface Stint {
    driver: string;
    team: string;
    startLap: number;
    endLap: number;
    compound: string;
    color: string;
  }

  interface Props {
    stints: Stint[];
    drivers: string[]; // ordered by finish position
    totalLaps: number;
    height?: number;
  }

  let { stints, drivers, totalLaps, height = 400 }: Props = $props();

  const COMPOUND_COLOR: Record<string, string> = {
    SOFT:         '#e8002d',
    MEDIUM:       '#f5c842',
    HARD:         '#e8eaf0',
    INTERMEDIATE: '#00c97e',
    WET:          '#64c4ff',
    UNKNOWN:      '#555b72',
  };

  const M = { top: 8, right: 24, bottom: 32, left: 96 };
  let containerEl: HTMLDivElement;
  let containerWidth = $state(800);
  let tooltipVisible = $state(false);
  let tooltipX = $state(0);
  let tooltipY = $state(0);
  let hovered = $state<Stint | null>(null);

  $effect(() => {
    const ro = new ResizeObserver(e => { containerWidth = e[0].contentRect.width || 800; });
    if (containerEl) ro.observe(containerEl);
    return () => ro.disconnect();
  });

  const innerW = $derived(containerWidth - M.left - M.right);
  const innerH = $derived(height - M.top - M.bottom);
  const rowH = $derived(innerH / Math.max(drivers.length, 1));
  const lapW = $derived(innerW / totalLaps);

  const xTicks = $derived(
    Array.from({ length: Math.floor(totalLaps / 10) + 1 }, (_, i) => i * 10)
      .filter(t => t <= totalLaps)
  );

  const compounds = ['SOFT', 'MEDIUM', 'HARD', 'INTERMEDIATE', 'WET'];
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
      <!-- Lap markers -->
      {#each xTicks as lap}
        {#if lap > 0}
          <line x1={lap * lapW} y1={0} x2={lap * lapW} y2={innerH}
            stroke="var(--grid-line)" stroke-width="1" stroke-dasharray="2 4" />
        {/if}
        <text x={lap * lapW} y={innerH + 16} text-anchor="middle"
          font-size="10.5" fill="var(--axis-color)" font-family="'Plus Jakarta Sans',sans-serif">
          {lap}
        </text>
      {/each}

      <!-- Rows -->
      {#each drivers as drv, di}
        {@const y = di * rowH}
        <!-- Row divider -->
        {#if di > 0}
          <line x1={0} y1={y} x2={innerW} y2={y}
            stroke="var(--grid-line)" stroke-width="0.5" />
        {/if}
        <!-- Driver label -->
        <text x={-8} y={y + rowH / 2} text-anchor="end" dominant-baseline="middle"
          font-size="11" fill="var(--text-secondary)"
          font-family="'Barlow Condensed',sans-serif" font-weight="500">
          P{di + 1} {drv}
        </text>

        <!-- Stints -->
        {#each stints.filter(s => s.driver === drv) as stint}
          {@const sx = stint.startLap * lapW}
          {@const sw = (stint.endLap - stint.startLap) * lapW}
          {@const cc = COMPOUND_COLOR[stint.compound] ?? COMPOUND_COLOR.UNKNOWN}
          <rect
            x={sx} y={y + rowH * 0.12}
            width={sw} height={rowH * 0.76}
            fill={cc}
            fill-opacity={hovered && hovered.driver !== drv ? 0.2 : 0.82}
            rx={2}
            style="transition: fill-opacity 120ms; cursor:default"
            onmouseenter={(e) => { hovered = stint; tooltipX = e.clientX; tooltipY = e.clientY; tooltipVisible = true; }}
            onmousemove={(e) => { tooltipX = e.clientX; tooltipY = e.clientY; }}
            role="presentation"
          />
          <!-- Compound label if wide enough -->
          {#if sw > 28}
            <text
              x={sx + sw / 2} y={y + rowH / 2}
              text-anchor="middle" dominant-baseline="middle"
              font-size="9.5"
              fill={cc === '#e8eaf0' ? '#0d0f14' : '#0d0f14'}
              fill-opacity="0.8"
              font-family="'Barlow Condensed',sans-serif" font-weight="700"
              pointer-events="none"
            >{stint.compound[0]}</text>
          {/if}
        {/each}
      {/each}

      <line x1={0} y1={0} x2={0} y2={innerH} stroke="var(--border)" stroke-width="1" />
      <line x1={0} y1={innerH} x2={innerW} y2={innerH} stroke="var(--border)" stroke-width="1" />
    </g>
  </svg>
</div>

<!-- Compound legend -->
<div class="legend">
  {#each compounds as c}
    <div class="legend-item">
      <span class="swatch" style="background:{COMPOUND_COLOR[c]}"></span>
      <span>{c.charAt(0) + c.slice(1).toLowerCase()}</span>
    </div>
  {/each}
</div>

<Tooltip x={tooltipX} y={tooltipY} visible={tooltipVisible}>
  {#snippet children()}
    {#if hovered}
      <div style="font-weight:600;margin-bottom:4px">{hovered.driver}</div>
      <div style="font-size:11.5px;color:var(--text-secondary)">
        Laps {hovered.startLap}–{hovered.endLap}
        ({hovered.endLap - hovered.startLap} laps)
      </div>
      <div style="font-size:11.5px;margin-top:2px;display:flex;align-items:center;gap:5px">
        <span style="width:8px;height:8px;border-radius:2px;background:{COMPOUND_COLOR[hovered.compound] ?? '#999'}"></span>
        {hovered.compound}
      </div>
    {/if}
  {/snippet}
</Tooltip>

<style>
  .legend {
    display: flex;
    gap: 12px;
    padding: 8px 0 0;
    flex-wrap: wrap;
  }
  .legend-item {
    display: flex;
    align-items: center;
    gap: 5px;
    font-size: 11px;
    color: var(--text-secondary);
  }
  .swatch {
    width: 10px;
    height: 10px;
    border-radius: 2px;
    flex-shrink: 0;
  }
</style>
