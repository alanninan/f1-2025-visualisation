<script lang="ts">
  import * as d3 from 'd3';
  import type { LapTime } from '$lib/data/index.svelte.js';
  import Tooltip from '$lib/components/ui/Tooltip.svelte';
  import { formatLapTime } from '$lib/utils/format.js';

  interface Props {
    laps: LapTime[];
    drivers: string[];        // selected driver codes to show
    driverColors: Record<string, string>; // code → team color
    round?: number | null;    // if set, filter to this round only; null = all rounds
    height?: number;
  }

  let { laps, drivers, driverColors, round = null, height = 320 }: Props = $props();

  const COMPOUND_COLORS: Record<string, string> = {
    SOFT:          '#e8002d',
    MEDIUM:        '#ffd700',
    HARD:          '#e8e8e8',
    INTERMEDIATE:  '#39b54a',
    WET:           '#0067ff',
  };

  // Filter and clean laps
  const filteredLaps = $derived(
    laps.filter(l =>
      drivers.includes(l.driver) &&
      (round == null || l.round === round) &&
      l.lap_time_sec != null &&
      l.tyre_life != null &&
      l.tyre_life > 1 &&          // exclude out lap
      !l.is_pit_in_lap &&
      !l.is_pit_out_lap &&
      l.compound != null &&
      l.lap_time_sec > 60 &&      // exclude safety car / formation laps
      l.lap_time_sec < 200        // exclude absurd outliers
    )
  );

  // Group by compound
  const byCompound = $derived.by(() => {
    const map = new Map<string, LapTime[]>();
    for (const lap of filteredLaps) {
      const c = lap.compound!;
      if (!map.has(c)) map.set(c, []);
      map.get(c)!.push(lap);
    }
    return map;
  });

  const compounds = $derived(Array.from(byCompound.keys()).sort());

  let containerEl: HTMLDivElement;
  let containerWidth = $state(800);

  $effect(() => {
    if (!containerEl) return;
    const ro = new ResizeObserver(e => { containerWidth = e[0].contentRect.width; });
    ro.observe(containerEl);
    return () => ro.disconnect();
  });

  const PAD = { top: 16, right: 16, bottom: 36, left: 52 };
  const innerW = $derived(containerWidth - PAD.left - PAD.right);
  const innerH = $derived(height - PAD.top - PAD.bottom);

  const xDomain = $derived.by<[number, number]>(() => {
    const lives = filteredLaps.map(l => l.tyre_life!);
    return lives.length > 0 ? [1, Math.max(...lives)] : [1, 30];
  });

  const yDomain = $derived.by<[number, number]>(() => {
    const times = filteredLaps.map(l => l.lap_time_sec!);
    if (times.length === 0) return [80, 120];
    const sorted = [...times].sort(d3.ascending);
    const q1 = d3.quantile(sorted, 0.02) ?? 80;
    const q3 = d3.quantile(sorted, 0.98) ?? 120;
    const pad = (q3 - q1) * 0.05;
    return [q1 - pad, q3 + pad];
  });

  const xScale = $derived(d3.scaleLinear().domain(xDomain).range([0, innerW]));
  const yScale = $derived(d3.scaleLinear().domain(yDomain).range([innerH, 0]));

  const yTicks = $derived(yScale.ticks(5));
  const xTicks = $derived(xScale.ticks(6));

  // Tooltip
  let tooltip = $state({ visible: false, x: 0, y: 0, driver: '', compound: '', lap: 0, time: 0, life: 0 });

  function onMouseMove(e: MouseEvent) {
    const svg = e.currentTarget as SVGElement;
    const rect = svg.getBoundingClientRect();
    const mx = e.clientX - rect.left - PAD.left;
    const my = e.clientY - rect.top - PAD.top;

    if (mx < 0 || mx > innerW || my < 0 || my > innerH) {
      tooltip = { ...tooltip, visible: false };
      return;
    }

    const life = xScale.invert(mx);
    const time = yScale.invert(my);

    // Find nearest dot
    let closest: LapTime | null = null;
    let minDist = Infinity;
    for (const lap of filteredLaps) {
      const dx = xScale(lap.tyre_life!) - mx;
      const dy = yScale(lap.lap_time_sec!) - my;
      const dist = Math.sqrt(dx * dx + dy * dy);
      if (dist < minDist && dist < 20) {
        minDist = dist;
        closest = lap;
      }
    }

    if (closest) {
      tooltip = {
        visible: true,
        x: e.clientX,
        y: e.clientY,
        driver: closest.driver,
        compound: closest.compound ?? '',
        lap: closest.lap_number ?? 0,
        time: closest.lap_time_sec ?? 0,
        life: closest.tyre_life ?? 0,
      };
    } else {
      tooltip = { ...tooltip, visible: false };
    }
  }

  function onMouseLeave() {
    tooltip = { ...tooltip, visible: false };
  }
</script>

<div bind:this={containerEl} style="width:100%">
  {#if containerWidth > 0}
    {#if filteredLaps.length === 0}
      <div style="padding:24px;color:var(--text-muted);font-size:13px">
        Lap time data not loaded or no clean laps for selected drivers.
      </div>
    {:else}
      <!-- Legends -->
      <div style="display:flex;gap:16px;margin-bottom:8px;flex-wrap:wrap;align-items:center">
        <div style="display:flex;gap:10px;flex-wrap:wrap">
          {#each compounds as c}
            <div style="display:flex;align-items:center;gap:5px;font-size:11px;color:var(--text-secondary)">
              <span style="width:10px;height:10px;border-radius:50%;background:{COMPOUND_COLORS[c] ?? '#888'};flex-shrink:0"></span>
              {c.slice(0,1)}{c.slice(1).toLowerCase()}
            </div>
          {/each}
        </div>
        <div style="width:1px;height:14px;background:var(--border);flex-shrink:0"></div>
        <div style="display:flex;gap:10px;flex-wrap:wrap">
          {#each drivers as drv}
            <div style="display:flex;align-items:center;gap:5px;font-size:11px;color:var(--text-secondary)">
              <span style="width:16px;height:2px;background:{driverColors[drv] ?? '#888'};flex-shrink:0"></span>
              {drv}
            </div>
          {/each}
        </div>
        <div style="font-size:10px;color:var(--text-muted);margin-left:auto">Lines = linear degradation trend</div>
      </div>

      <svg width={containerWidth} {height} role="img"
        onmousemove={onMouseMove}
        onmouseleave={onMouseLeave}
      >
        <g transform="translate({PAD.left},{PAD.top})">
          <!-- Grid -->
          {#each yTicks as tick}
            <line x1={0} x2={innerW} y1={yScale(tick)} y2={yScale(tick)} stroke="var(--grid-line)" />
            <text x={-8} y={yScale(tick)} dy="0.35em" text-anchor="end" font-size="10" fill="var(--axis-color)" font-family="var(--font-body)">
              {formatLapTime(tick)}
            </text>
          {/each}
          {#each xTicks as tick}
            <text x={xScale(tick)} y={innerH + 16} text-anchor="middle" font-size="10" fill="var(--axis-color)" font-family="var(--font-body)">{tick}</text>
          {/each}

          <!-- Axis labels -->
          <text x={innerW / 2} y={innerH + 30} text-anchor="middle" font-size="10" fill="var(--axis-color)" font-family="var(--font-body)">Tyre age (laps)</text>
          <text
            transform="rotate(-90)"
            x={-(innerH / 2)} y={-42}
            text-anchor="middle" font-size="10" fill="var(--axis-color)" font-family="var(--font-body)"
          >Lap time</text>

          <!-- Scatter dots -->
          {#each filteredLaps as lap}
            {@const cx = xScale(lap.tyre_life!)}
            {@const cy = yScale(lap.lap_time_sec!)}
            {@const cc = COMPOUND_COLORS[lap.compound ?? ''] ?? '#888'}
            <circle
              {cx} {cy} r={2.5}
              fill={cc}
              opacity={0.45}
              pointer-events="none"
            />
          {/each}

          <!-- Trend lines per driver per compound — linear regression -->
          {#each drivers as drv}
            {#each compounds as cmp}
              {@const drvLaps = filteredLaps.filter(l => l.driver === drv && l.compound === cmp)}
              {#if drvLaps.length >= 4}
                {@const cc = driverColors[drv] ?? '#888'}
                {@const xs = drvLaps.map(l => l.tyre_life!)}
                {@const ys = drvLaps.map(l => l.lap_time_sec!)}
                {@const n = xs.length}
                {@const xMean = xs.reduce((a, b) => a + b, 0) / n}
                {@const yMean = ys.reduce((a, b) => a + b, 0) / n}
                {@const slope = xs.reduce((s, x, i) => s + (x - xMean) * (ys[i] - yMean), 0) / xs.reduce((s, x) => s + (x - xMean) ** 2, 0)}
                {@const intercept = yMean - slope * xMean}
                {@const x0 = Math.min(...xs)}
                {@const x1 = Math.max(...xs)}
                <line
                  x1={xScale(x0)} y1={yScale(slope * x0 + intercept)}
                  x2={xScale(x1)} y2={yScale(slope * x1 + intercept)}
                  stroke={cc}
                  stroke-width={2.5}
                  opacity={0.85}
                  pointer-events="none"
                />
              {/if}
            {/each}
          {/each}
        </g>
      </svg>
    {/if}
  {/if}
</div>

<Tooltip x={tooltip.x} y={tooltip.y} visible={tooltip.visible}>
  <div style="display:flex;align-items:center;gap:6px;margin-bottom:3px">
    <span style="width:8px;height:8px;border-radius:50%;background:{driverColors[tooltip.driver] ?? '#888'};flex-shrink:0"></span>
    <strong style="font-family:var(--font-display);font-size:13px">{tooltip.driver}</strong>
  </div>
  <div style="font-size:11px;color:var(--text-secondary)">
    {tooltip.compound} · Lap {tooltip.lap} · Age {tooltip.life}
  </div>
  <div style="font-size:12px;font-family:var(--font-display);font-weight:700;margin-top:2px">
    {formatLapTime(tooltip.time)}
  </div>
</Tooltip>
