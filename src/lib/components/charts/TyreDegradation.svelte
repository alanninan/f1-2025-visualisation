<script lang="ts">
  import * as d3 from 'd3';
  import type { LapTime } from '$lib/data/index.svelte.js';
  import { formatLapTime } from '$lib/utils/format.js';

  interface Props {
    laps: LapTime[];
    round?: number | null;
    height?: number;
  }

  let { laps, round = null, height = 260 }: Props = $props();

  const COMPOUND_COLORS: Record<string, string> = {
    SOFT:          '#e8002d',
    MEDIUM:        '#ffd700',
    HARD:          '#e8e8e8',
    INTERMEDIATE:  '#39b54a',
    WET:           '#0067ff',
  };

  const COMPOUND_ORDER = ['SOFT', 'MEDIUM', 'HARD', 'INTERMEDIATE', 'WET'];

  // Clean laps
  const filteredLaps = $derived(
    laps.filter(l =>
      (round == null || l.round === round) &&
      l.lap_time_sec != null &&
      l.tyre_life != null &&
      l.tyre_life >= 1 &&
      !l.is_pit_in_lap &&
      !l.is_pit_out_lap &&
      l.compound != null &&
      l.lap_time_sec > 60 &&
      l.lap_time_sec < 200
    )
  );

  // For each compound: mean lap time at each tyre age
  const seriesData = $derived.by(() => {
    const compounds = COMPOUND_ORDER.filter(c =>
      filteredLaps.some(l => l.compound === c)
    );

    return compounds.map(cmp => {
      const cmpLaps = filteredLaps.filter(l => l.compound === cmp);

      // Group by tyre_life, compute mean
      const byAge = d3.rollup(
        cmpLaps,
        vs => d3.mean(vs, l => l.lap_time_sec!) ?? 0,
        l => l.tyre_life!
      );

      const points = Array.from(byAge.entries())
        .map(([age, mean]) => ({ age, mean }))
        .sort((a, b) => a.age - b.age)
        .filter(p => p.mean > 0);

      return { cmp, color: COMPOUND_COLORS[cmp] ?? '#888', points };
    }).filter(s => s.points.length >= 2);
  });

  let containerEl: HTMLDivElement;
  let containerWidth = $state(800);

  $effect(() => {
    if (!containerEl) return;
    const ro = new ResizeObserver(e => { containerWidth = e[0].contentRect.width; });
    ro.observe(containerEl);
    return () => ro.disconnect();
  });

  const PAD = { top: 16, right: 80, bottom: 36, left: 52 };
  const innerW = $derived(containerWidth - PAD.left - PAD.right);
  const innerH = $derived(height - PAD.top - PAD.bottom);

  const xDomain = $derived.by<[number, number]>(() => {
    const ages = seriesData.flatMap(s => s.points.map(p => p.age));
    return ages.length > 0 ? [1, Math.max(...ages)] : [1, 30];
  });

  const yDomain = $derived.by<[number, number]>(() => {
    const means = seriesData.flatMap(s => s.points.map(p => p.mean));
    if (means.length === 0) return [80, 120];
    const min = Math.min(...means);
    const max = Math.max(...means);
    const pad = (max - min) * 0.1 || 1;
    return [min - pad, max + pad];
  });

  const xScale = $derived(d3.scaleLinear().domain(xDomain).range([0, innerW]));
  const yScale = $derived(d3.scaleLinear().domain(yDomain).range([innerH, 0]));

  const lineGen = $derived(
    d3.line<{ age: number; mean: number }>()
      .x(d => xScale(d.age))
      .y(d => yScale(d.mean))
      .curve(d3.curveMonotoneX)
  );

  const yTicks = $derived(yScale.ticks(5));
  const xTicks = $derived(xScale.ticks(6));

  // Tooltip: hover the line label area
  let hoveredCmp = $state<string | null>(null);
</script>

<div bind:this={containerEl} style="width:100%">
  {#if containerWidth > 0}
    {#if seriesData.length === 0}
      <div style="padding:24px;color:var(--text-muted);font-size:13px">
        No tyre data for this race.
      </div>
    {:else}
      <svg width={containerWidth} {height} role="img"
        onmouseleave={() => hoveredCmp = null}
      >
        <g transform="translate({PAD.left},{PAD.top})">
          <!-- Grid -->
          {#each yTicks as tick}
            <line x1={0} x2={innerW} y1={yScale(tick)} y2={yScale(tick)}
              stroke="var(--grid-line)" stroke-width="1" />
            <text x={-8} y={yScale(tick)} dy="0.35em" text-anchor="end"
              font-size="10" fill="var(--axis-color)" font-family="var(--font-body)">
              {formatLapTime(tick)}
            </text>
          {/each}

          {#each xTicks as tick}
            <text x={xScale(tick)} y={innerH + 16} text-anchor="middle"
              font-size="10" fill="var(--axis-color)" font-family="var(--font-body)">
              {tick}
            </text>
          {/each}

          <!-- Axis labels -->
          <text x={innerW / 2} y={innerH + 30} text-anchor="middle"
            font-size="10" fill="var(--axis-color)" font-family="var(--font-body)">
            Tyre age (laps)
          </text>
          <text transform="rotate(-90)" x={-(innerH / 2)} y={-42}
            text-anchor="middle" font-size="10" fill="var(--axis-color)" font-family="var(--font-body)">
            Mean lap time (s)
          </text>

          <!-- Lines -->
          {#each seriesData as s}
            {@const faded = hoveredCmp != null && hoveredCmp !== s.cmp}
            <path
              d={lineGen(s.points) ?? ''}
              fill="none"
              stroke={s.color}
              stroke-width={hoveredCmp === s.cmp ? 3 : 2}
              opacity={faded ? 0.15 : 0.9}
              style="cursor:pointer;transition:opacity 150ms,stroke-width 100ms"
              onmouseenter={() => hoveredCmp = s.cmp}
              role="presentation"
            />
            <!-- End label -->
            {@const last = s.points[s.points.length - 1]}
            <text
              x={xScale(last.age) + 6}
              y={yScale(last.mean)}
              dy="0.35em"
              font-size="11"
              font-weight="600"
              font-family="var(--font-display)"
              fill={s.color}
              opacity={faded ? 0.15 : 1}
              style="transition:opacity 150ms"
            >{s.cmp.slice(0,1)}{s.cmp.slice(1).toLowerCase()}</text>
          {/each}
        </g>
      </svg>

      <!-- Compound legend -->
      <div style="display:flex;gap:14px;margin-top:6px;flex-wrap:wrap">
        {#each seriesData as s}
          <div style="display:flex;align-items:center;gap:5px;font-size:11px;color:var(--text-secondary)">
            <span style="width:20px;height:2px;background:{s.color};flex-shrink:0;border-radius:1px"></span>
            {s.cmp.slice(0,1)}{s.cmp.slice(1).toLowerCase()}
          </div>
        {/each}
        <span style="font-size:10px;color:var(--text-muted);margin-left:auto">Mean lap time per tyre age across all drivers in this race</span>
      </div>
    {/if}
  {/if}
</div>
