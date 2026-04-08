<script lang="ts">
  import * as d3 from 'd3';
  import Tooltip from '$lib/components/ui/Tooltip.svelte';

  interface Series {
    key: string;
    label: string;
    color: string;
    points: { x: number; y: number }[]; // y = championship position (1 = best)
  }

  interface Props {
    series: Series[];
    maxPos?: number;
    height?: number;
    xFormat?: (v: number) => string;
  }

  let { series, maxPos = 20, height = 380, xFormat = String }: Props = $props();

  const M = { top: 16, right: 80, bottom: 40, left: 36 };
  let containerEl: HTMLDivElement;
  let containerWidth = $state(800);
  let tooltipVisible = $state(false);
  let tooltipX = $state(0);
  let tooltipY = $state(0);
  let hoveredKey = $state<string | null>(null);
  let tooltipData = $state<{ label: string; pos: number; color: string } | null>(null);

  $effect(() => {
    const ro = new ResizeObserver(e => { containerWidth = e[0].contentRect.width || 800; });
    if (containerEl) ro.observe(containerEl);
    return () => ro.disconnect();
  });

  const innerW = $derived(containerWidth - M.left - M.right);
  const innerH = $derived(height - M.top - M.bottom);

  const allX = $derived(series.flatMap(s => s.points.map(p => p.x)));
  const xScale = $derived(
    d3.scaleLinear().domain([Math.min(...allX), Math.max(...allX)]).range([0, innerW])
  );
  const yScale = $derived(
    d3.scaleLinear().domain([1, maxPos]).range([0, innerH])
  );

  const lineGen = $derived(
    d3.line<{ x: number; y: number }>()
      .x(d => xScale(d.x))
      .y(d => yScale(d.y))
      .curve(d3.curveMonotoneX)
  );

  const positions = $derived(d3.range(1, Math.min(maxPos, 20) + 1));
  const xTicks = $derived(xScale.ticks(12));

  function onPathHover(key: string, e: MouseEvent) {
    hoveredKey = key;
    const s = series.find(s => s.key === key);
    tooltipX = e.clientX;
    tooltipY = e.clientY;
    tooltipVisible = true;
    // Find nearest round
    const svgEl = (e.currentTarget as SVGPathElement).ownerSVGElement!;
    const rect = svgEl.getBoundingClientRect();
    const mx = e.clientX - rect.left - M.left;
    const roundX = Math.round(xScale.invert(mx));
    const pt = s?.points.find(p => p.x === roundX);
    if (s && pt) tooltipData = { label: s.label, pos: pt.y, color: s.color };
  }

  function opacity(key: string): number {
    if (!hoveredKey) return 1;
    return key === hoveredKey ? 1 : 0.15;
  }
</script>

<div class="wrap" bind:this={containerEl}>
  <svg
    viewBox="0 0 {containerWidth} {height}"
    width={containerWidth}
    {height}
    onmouseleave={() => { hoveredKey = null; tooltipVisible = false; }}
    role="img"
  >
    <g transform="translate({M.left},{M.top})">
      <!-- Horizontal grid per position -->
      {#each positions as pos}
        <line
          x1={0} y1={yScale(pos)}
          x2={innerW} y2={yScale(pos)}
          stroke="var(--grid-line)" stroke-width="1"
        />
        <text
          x={-6} y={yScale(pos)}
          text-anchor="end"
          dominant-baseline="middle"
          font-size="10.5"
          fill="var(--axis-color)"
          font-family="'IBM Plex Sans', sans-serif"
        >P{pos}</text>
      {/each}

      <!-- X ticks -->
      {#each xTicks as tick}
        <text
          x={xScale(tick)} y={innerH + 16}
          text-anchor="middle"
          font-size="11"
          fill="var(--axis-color)"
          font-family="'IBM Plex Sans', sans-serif"
        >{xFormat(tick)}</text>
      {/each}

      <!-- Axes -->
      <line x1={0} y1={0} x2={0} y2={innerH} stroke="var(--border)" stroke-width="1" />
      <line x1={0} y1={innerH} x2={innerW} y2={innerH} stroke="var(--border)" stroke-width="1" />

      <!-- Lines -->
      {#each series as s (s.key)}
        <path
          d={lineGen(s.points) ?? ''}
          fill="none"
          stroke={s.color}
          stroke-width={hoveredKey === s.key ? 3 : 2}
          opacity={opacity(s.key)}
          style="transition: opacity 200ms, stroke-width 100ms; cursor: pointer"
          onmousemove={(e) => onPathHover(s.key, e)}
          role="presentation"
        />
        <!-- End label -->
        {#if s.points.length > 0}
          {@const last = s.points[s.points.length - 1]}
          <text
            x={xScale(last.x) + 6}
            y={yScale(last.y)}
            dominant-baseline="middle"
            font-size="11"
            font-weight={hoveredKey === s.key ? '600' : '400'}
            fill={s.color}
            opacity={opacity(s.key)}
            font-family="'DM Sans', sans-serif"
            style="transition: opacity 200ms"
          >{s.label}</text>
        {/if}
      {/each}

      <!-- Dots at each point for hovered series -->
      {#if hoveredKey}
        {#each series.filter(s => s.key === hoveredKey) as s}
          {#each s.points as pt}
            <circle
              cx={xScale(pt.x)} cy={yScale(pt.y)}
              r="3.5"
              fill={s.color}
              stroke="var(--bg-secondary)"
              stroke-width="1.5"
            />
          {/each}
        {/each}
      {/if}
    </g>
  </svg>
</div>

<Tooltip x={tooltipX} y={tooltipY} visible={tooltipVisible}>
  {#snippet children()}
    {#if tooltipData}
      <div style="display:flex;align-items:center;gap:7px">
        <span style="width:8px;height:8px;border-radius:50%;background:{tooltipData.color}"></span>
        <span style="font-weight:600">{tooltipData.label}</span>
        <span style="color:var(--text-muted)">P{tooltipData.pos}</span>
      </div>
    {/if}
  {/snippet}
</Tooltip>

<style>
  .wrap { width: 100%; }
</style>
