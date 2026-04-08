<script lang="ts">
  import * as d3 from 'd3';
  import Tooltip from '$lib/components/ui/Tooltip.svelte';

  interface Series {
    key: string;
    label: string;
    color: string;
    points: { x: number; y: number }[];
  }

  interface Props {
    series: Series[];
    width?: number;
    height?: number;
    xLabel?: string;
    yLabel?: string;
    xFormat?: (v: number) => string;
    yFormat?: (v: number) => string;
    animated?: boolean;
    highlightKey?: string | null;
  }

  let {
    series,
    width = 800,
    height = 340,
    xLabel = '',
    yLabel = '',
    xFormat = String,
    yFormat = String,
    animated = true,
    highlightKey = null,
  }: Props = $props();

  const M = { top: 16, right: 24, bottom: 44, left: 56 };

  let svgEl = $state<SVGSVGElement | undefined>();
  let containerEl: HTMLDivElement;
  let containerWidth = $state(800);
  let tooltipVisible = $state(false);
  let tooltipX = $state(0);
  let tooltipY = $state(0);
  let tooltipContent = $state<{ label: string; value: string; color: string }[]>([]);
  let tooltipRound = $state<number | null>(null);

  $effect(() => {
    const ro = new ResizeObserver(entries => {
      containerWidth = entries[0].contentRect.width || width;
    });
    if (containerEl) ro.observe(containerEl);
    return () => ro.disconnect();
  });

  const innerW = $derived(containerWidth - M.left - M.right);
  const innerH = $derived(height - M.top - M.bottom);

  const allX = $derived(series.flatMap(s => s.points.map(p => p.x)));
  const allY = $derived(series.flatMap(s => s.points.map(p => p.y)));

  const xScale = $derived(
    d3.scaleLinear()
      .domain([Math.min(...allX), Math.max(...allX)])
      .range([0, innerW])
  );
  const yScale = $derived(
    d3.scaleLinear()
      .domain([0, Math.max(...allY) * 1.05])
      .range([innerH, 0])
      .nice()
  );

  const lineGen = $derived(
    d3.line<{ x: number; y: number }>()
      .x(d => xScale(d.x))
      .y(d => yScale(d.y))
      .curve(d3.curveMonotoneX)
  );

  const yTicks = $derived(yScale.ticks(6));
  const xTicks = $derived(xScale.ticks(12));

  // Fade-in animation: avoids getTotalLength issues on resize
  let revealed = $state(false);
  $effect(() => {
    if (!animated) return;
    const frame = requestAnimationFrame(() => { revealed = true; });
    return () => cancelAnimationFrame(frame);
  });

  function onMouseMove(e: MouseEvent) {
    const rect = svgEl!.getBoundingClientRect();
    const mx = e.clientX - rect.left - M.left;
    const roundX = Math.round(xScale.invert(mx));
    tooltipRound = roundX;
    tooltipContent = series
      .filter(s => highlightKey === null || s.key === highlightKey)
      .map(s => {
        const pt = s.points.find(p => p.x === roundX);
        return pt ? { label: s.label, value: yFormat(pt.y), color: s.color } : null;
      })
      .filter(Boolean) as { label: string; value: string; color: string }[];
    tooltipX = e.clientX;
    tooltipY = e.clientY;
    tooltipVisible = tooltipContent.length > 0;
  }

  function onMouseLeave() {
    tooltipVisible = false;
    tooltipRound = null;
  }

  function seriesOpacity(key: string): number {
    if (!highlightKey) return 1;
    return key === highlightKey ? 1 : 0.18;
  }
</script>

<div class="wrap" bind:this={containerEl}>
  <svg
    bind:this={svgEl}
    viewBox="0 0 {containerWidth} {height}"
    width={containerWidth}
    {height}
    onmousemove={onMouseMove}
    onmouseleave={onMouseLeave}
    role="img"
  >
    <g transform="translate({M.left},{M.top})">
      <!-- Grid lines -->
      {#each yTicks as tick}
        <line
          x1={0} y1={yScale(tick)}
          x2={innerW} y2={yScale(tick)}
          stroke="var(--grid-line)" stroke-width="1"
          stroke-dasharray="3 3"
        />
        <text
          x={-8} y={yScale(tick)}
          text-anchor="end"
          dominant-baseline="middle"
          font-size="11"
          fill="var(--axis-color)"
          font-family="'IBM Plex Sans', sans-serif"
        >{yFormat(tick)}</text>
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
      <line x1={0} y1={innerH} x2={innerW} y2={innerH} stroke="var(--border)" stroke-width="1" />
      <line x1={0} y1={0} x2={0} y2={innerH} stroke="var(--border)" stroke-width="1" />

      <!-- Hover crosshair -->
      {#if tooltipRound !== null}
        <line
          x1={xScale(tooltipRound)} y1={0}
          x2={xScale(tooltipRound)} y2={innerH}
          stroke="var(--border-hover)" stroke-width="1"
          stroke-dasharray="4 3"
        />
      {/if}

      <!-- Series lines -->
      {#each series as s, i (s.key)}
        <path
          class="line-path"
          d={lineGen(s.points) ?? ''}
          fill="none"
          stroke={s.color}
          stroke-width={highlightKey === s.key ? 2.5 : 2}
          opacity={seriesOpacity(s.key) * (revealed ? 1 : 0)}
          style="transition: opacity {animated ? `1s cubic-bezier(.4,0,.2,1) ${i * 80}ms` : '250ms'}"
        />
        <!-- Dots on hover round -->
        {#if tooltipRound !== null}
          {#each s.points.filter(p => p.x === tooltipRound) as pt}
            <circle
              cx={xScale(pt.x)} cy={yScale(pt.y)}
              r="4"
              fill={s.color}
              stroke="var(--bg-secondary)"
              stroke-width="2"
              opacity={seriesOpacity(s.key)}
            />
          {/each}
        {/if}
      {/each}

      <!-- Axis labels -->
      {#if xLabel}
        <text
          x={innerW / 2} y={innerH + 36}
          text-anchor="middle"
          font-size="11"
          fill="var(--text-muted)"
          font-family="'IBM Plex Sans', sans-serif"
        >{xLabel}</text>
      {/if}
      {#if yLabel}
        <text
          x={-innerH / 2} y={-44}
          transform="rotate(-90)"
          text-anchor="middle"
          font-size="11"
          fill="var(--text-muted)"
          font-family="'IBM Plex Sans', sans-serif"
        >{yLabel}</text>
      {/if}
    </g>
  </svg>
</div>

<Tooltip x={tooltipX} y={tooltipY} visible={tooltipVisible}>
  {#snippet children()}
    {#if tooltipRound !== null}
      <div style="font-size:11px;color:var(--text-muted);margin-bottom:6px;font-weight:500">
        Round {tooltipRound}
      </div>
    {/if}
    {#each tooltipContent as row}
      <div style="display:flex;align-items:center;gap:7px;margin-bottom:3px">
        <span style="width:8px;height:8px;border-radius:50%;background:{row.color};flex-shrink:0"></span>
        <span style="color:var(--text-secondary);flex:1">{row.label}</span>
        <span style="font-weight:600;font-family:'DM Sans',sans-serif">{row.value}</span>
      </div>
    {/each}
  {/snippet}
</Tooltip>

<style>
  .wrap { width: 100%; }
</style>
