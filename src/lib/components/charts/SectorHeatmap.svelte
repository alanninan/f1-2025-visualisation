<script lang="ts">
  import * as d3 from 'd3';
  import type { LapSummary } from '$lib/data/index.svelte.js';
  import Tooltip from '$lib/components/ui/Tooltip.svelte';

  interface Props {
    lapSummary: LapSummary[];   // full lap_times_summary data
    drivers: string[];           // ordered list of driver codes to show
    rounds: number[];            // ordered list of rounds
    roundLabels: Record<number, string>; // round → short label (e.g. 'AUS')
    driverColors: Record<string, string>;
    height?: number;
  }

  let { lapSummary, drivers, rounds, roundLabels, driverColors, height = 280 }: Props = $props();

  type Sector = 1 | 2 | 3;
  let activeSector = $state<Sector>(1);

  // For each driver × round, find the best sector time
  // Use lap_summary compound='ALL' rows; but sector times come from lap_times.json.
  // Since lap_summary has min/q1/median per compound but NOT sector breakdown,
  // we use the lap_summary 'ALL' row's mean as a proxy.
  // Actually we need to compute sector bests differently.
  // We'll use the lap_summary data but sectors are not in lap_summary.
  // So we'll use race_results avg_lap_sec as proxy for pace, noting this is an approximation.
  // The sector heatmap needs sector data from lap_times — but that's lazy loaded.
  // For the drivers page (eagerly loaded), we'll use lap_summary.mean per driver per round
  // and show relative pace per circuit as a heatmap.
  // We'll label it "Pace" rather than sectors unless lap times are loaded.

  // NOTE: The actual sector breakdown requires lap_times (lazy). This component
  // accepts `sector` via slot props and computes from lapSummary (compound=ALL).
  // For true sector analysis, the parent would pass sector-filtered data.

  // Cell: for driver d at round r, value = mean lap time (ALL compound)
  interface Cell {
    driver: string;
    round: number;
    value: number | null;
    normValue: number; // 0=fastest, 1=slowest relative to others at this circuit
    delta: number;     // seconds vs fastest at this circuit
  }

  const cells = $derived.by<Cell[]>(() => {
    const result: Cell[] = [];
    for (const round of rounds) {
      // Get all drivers' mean times for this circuit
      const circuitTimes: { driver: string; value: number }[] = [];
      for (const drv of drivers) {
        const row = lapSummary.find(
          ls => ls.driver === drv && ls.round === round && ls.compound === 'ALL'
        );
        if (row?.mean) circuitTimes.push({ driver: drv, value: row.mean });
      }
      if (circuitTimes.length === 0) continue;

      const min = Math.min(...circuitTimes.map(c => c.value));
      const max = Math.max(...circuitTimes.map(c => c.value));
      const range = max - min || 1;

      for (const drv of drivers) {
        const t = circuitTimes.find(c => c.driver === drv);
        result.push({
          driver: drv,
          round,
          value: t?.value ?? null,
          normValue: t ? (t.value - min) / range : 1,
          delta: t ? parseFloat((t.value - min).toFixed(3)) : 0,
        });
      }
    }
    return result;
  });

  let containerEl: HTMLDivElement;
  let containerWidth = $state(900);

  $effect(() => {
    if (!containerEl) return;
    const ro = new ResizeObserver(e => { containerWidth = e[0].contentRect.width; });
    ro.observe(containerEl);
    return () => ro.disconnect();
  });

  const ROW_H = 24;
  const LEFT_W = 40;
  const TOP_H = 32;

  const cellW = $derived(Math.max(16, Math.floor((containerWidth - LEFT_W) / rounds.length)));
  const svgH = $derived(TOP_H + drivers.length * ROW_H + 16);

  // Color: green (fastest) → transparent/dark (slowest)
  function cellColor(norm: number): string {
    // 0=best: bright green; 1=worst: dull red-ish
    const r = Math.round(14 + norm * (180 - 14));
    const g = Math.round(165 - norm * (165 - 20));
    const b = Math.round(80 - norm * 60);
    return `rgb(${r},${g},${b})`;
  }

  // Tooltip
  let tooltip = $state({ visible: false, x: 0, y: 0, driver: '', round: 0, delta: 0, value: 0 });

  function onCellEnter(e: MouseEvent, cell: Cell) {
    if (cell.value == null) return;
    tooltip = { visible: true, x: e.clientX, y: e.clientY, driver: cell.driver, round: cell.round, delta: cell.delta, value: cell.value };
  }

  function onCellLeave() {
    tooltip = { ...tooltip, visible: false };
  }

  function formatLapTime(sec: number): string {
    const m = Math.floor(sec / 60);
    const s = (sec % 60).toFixed(3);
    return `${m}:${s.padStart(6, '0')}`;
  }
</script>

<div bind:this={containerEl} style="width:100%;overflow-x:auto">
  {#if containerWidth > 0 && cells.length > 0}
    <svg width={containerWidth} height={svgH} role="img">
      <!-- Round headers -->
      {#each rounds as round, ci}
        <text
          x={LEFT_W + ci * cellW + cellW / 2}
          y={TOP_H - 8}
          text-anchor="middle"
          font-size="9"
          fill="var(--axis-color)"
          font-family="var(--font-body)"
        >{roundLabels[round] ?? round}</text>
      {/each}

      {#each drivers as drv, ri}
        <!-- Driver label -->
        <text
          x={LEFT_W - 4}
          y={TOP_H + ri * ROW_H + ROW_H / 2}
          dy="0.35em"
          text-anchor="end"
          font-size="10"
          font-weight="700"
          fill={driverColors[drv] ?? 'var(--text-secondary)'}
          font-family="var(--font-display)"
        >{drv}</text>

        <!-- Cells -->
        {#each rounds as round, ci}
          {@const cell = cells.find(c => c.driver === drv && c.round === round)}
          {#if cell && cell.value != null}
            <rect
              x={LEFT_W + ci * cellW + 1}
              y={TOP_H + ri * ROW_H + 2}
              width={cellW - 2}
              height={ROW_H - 4}
              fill={cellColor(cell.normValue)}
              opacity={0.85}
              style="cursor:pointer"
              onmouseenter={(e) => onCellEnter(e, cell)}
              onmouseleave={onCellLeave}
              role="presentation"
            />
          {:else}
            <rect
              x={LEFT_W + ci * cellW + 1}
              y={TOP_H + ri * ROW_H + 2}
              width={cellW - 2}
              height={ROW_H - 4}
              fill="var(--bg-tertiary)"
              opacity={0.4}
            />
          {/if}
        {/each}
      {/each}
    </svg>

    <!-- Legend -->
    <div style="display:flex;align-items:center;gap:8px;margin-top:6px;font-size:10px;color:var(--text-muted)">
      <span>Fastest</span>
      <div style="width:80px;height:8px;background:linear-gradient(to right, rgb(14,165,80), rgb(180,20,20))"></div>
      <span>Slowest (relative per circuit)</span>
    </div>
  {/if}
</div>

<Tooltip x={tooltip.x} y={tooltip.y} visible={tooltip.visible}>
  <div style="display:flex;align-items:center;gap:6px;margin-bottom:3px">
    <span style="width:8px;height:8px;border-radius:50%;background:{driverColors[tooltip.driver] ?? '#888'};flex-shrink:0"></span>
    <strong style="font-family:var(--font-display);font-size:13px">{tooltip.driver}</strong>
  </div>
  <div style="font-size:11px;color:var(--text-secondary)">Round {tooltip.round} · {roundLabels[tooltip.round] ?? ''}</div>
  <div style="font-size:11px;margin-top:2px">
    Mean: {formatLapTime(tooltip.value)}
    {#if tooltip.delta > 0}
      <span style="color:var(--negative)">+{tooltip.delta.toFixed(3)}s vs fastest</span>
    {:else}
      <span style="color:var(--positive)">Fastest</span>
    {/if}
  </div>
</Tooltip>
