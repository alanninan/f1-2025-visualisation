<script lang="ts">
  import * as d3 from 'd3';
  import Tooltip from '$lib/components/ui/Tooltip.svelte';

  interface Dot {
    key: string;
    label: string;
    color: string;
    x: number;
    y: number;
    r?: number; // radius size (optional, mapped to a scale)
  }

  interface Props {
    dots: Dot[];
    height?: number;
    xLabel?: string;
    yLabel?: string;
    xFormat?: (v: number) => string;
    yFormat?: (v: number) => string;
    xInvert?: boolean;
    yInvert?: boolean;
    refLine?: boolean; // draw y=x diagonal
  }

  let {
    dots,
    height = 320,
    xLabel = '',
    yLabel = '',
    xFormat = (v: number) => String(v),
    yFormat = (v: number) => String(v),
    xInvert = false,
    yInvert = false,
    refLine = false,
  }: Props = $props();

  const M = { top: 16, right: 24, bottom: 48, left: 60 };
  let containerEl: HTMLDivElement;
  let containerWidth = $state(500);
  let tooltipVisible = $state(false);
  let tooltipX = $state(0);
  let tooltipY = $state(0);
  let hovered = $state<Dot | null>(null);

  $effect(() => {
    const ro = new ResizeObserver(e => { containerWidth = e[0].contentRect.width || 500; });
    if (containerEl) ro.observe(containerEl);
    return () => ro.disconnect();
  });

  const innerW = $derived(containerWidth - M.left - M.right);
  const innerH = $derived(height - M.top - M.bottom);

  const xVals = $derived(dots.map(d => d.x));
  const yVals = $derived(dots.map(d => d.y));
  const rVals = $derived(dots.map(d => d.r ?? 1));

  const xScale = $derived(
    d3.scaleLinear()
      .domain([Math.min(...xVals) * 0.95, Math.max(...xVals) * 1.05])
      .range(xInvert ? [innerW, 0] : [0, innerW])
      .nice()
  );
  const yScale = $derived(
    d3.scaleLinear()
      .domain([Math.min(...yVals) * 0.95, Math.max(...yVals) * 1.05])
      .range(yInvert ? [0, innerH] : [innerH, 0])
      .nice()
  );
  const rScale = $derived(
    d3.scaleSqrt().domain([Math.min(...rVals), Math.max(...rVals)]).range([4, 12])
  );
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
      <!-- Grid -->
      {#each xScale.ticks(5) as tick}
        <line x1={xScale(tick)} y1={0} x2={xScale(tick)} y2={innerH}
          stroke="var(--grid-line)" stroke-width="1" stroke-dasharray="3 3" />
        <text x={xScale(tick)} y={innerH + 14} text-anchor="middle"
          font-size="10.5" fill="var(--axis-color)" font-family="'Plus Jakarta Sans',sans-serif">
          {xFormat(tick)}
        </text>
      {/each}
      {#each yScale.ticks(5) as tick}
        <line x1={0} y1={yScale(tick)} x2={innerW} y2={yScale(tick)}
          stroke="var(--grid-line)" stroke-width="1" stroke-dasharray="3 3" />
        <text x={-8} y={yScale(tick)} text-anchor="end" dominant-baseline="middle"
          font-size="10.5" fill="var(--axis-color)" font-family="'Plus Jakarta Sans',sans-serif">
          {yFormat(tick)}
        </text>
      {/each}

      <!-- Reference line y=x -->
      {#if refLine}
        {@const ext = [Math.min(...xVals, ...yVals) * 0.95, Math.max(...xVals, ...yVals) * 1.05]}
        <line
          x1={xScale(ext[0])} y1={yScale(ext[0])}
          x2={xScale(ext[1])} y2={yScale(ext[1])}
          stroke="var(--text-muted)" stroke-width="1" stroke-dasharray="5 4" opacity="0.5"
        />
      {/if}

      <!-- Dots -->
      {#each dots as dot (dot.key)}
        <g
          style="cursor:default"
          onmouseenter={(e) => { hovered = dot; tooltipX = e.clientX; tooltipY = e.clientY; tooltipVisible = true; }}
          onmousemove={(e) => { tooltipX = e.clientX; tooltipY = e.clientY; }}
          role="presentation"
        >
          <circle
            cx={xScale(dot.x)} cy={yScale(dot.y)}
            r={rScale(dot.r ?? 1)}
            fill={dot.color}
            fill-opacity={hovered ? (hovered.key === dot.key ? 0.9 : 0.2) : 0.7}
            stroke={hovered?.key === dot.key ? dot.color : 'transparent'}
            stroke-width="2"
            style="transition: fill-opacity 150ms"
          />
          <text
            x={xScale(dot.x)} y={yScale(dot.y) - rScale(dot.r ?? 1) - 4}
            text-anchor="middle" font-size="10.5"
            fill={dot.color}
            opacity={hovered ? (hovered.key === dot.key ? 1 : 0.2) : 0.9}
            font-family="'Barlow Condensed',sans-serif" font-weight="600"
            style="transition: opacity 150ms"
          >{dot.label}</text>
        </g>
      {/each}

      <!-- Axes -->
      <line x1={0} y1={0} x2={0} y2={innerH} stroke="var(--border)" stroke-width="1" />
      <line x1={0} y1={innerH} x2={innerW} y2={innerH} stroke="var(--border)" stroke-width="1" />

      {#if xLabel}
        <text x={innerW / 2} y={innerH + 36} text-anchor="middle"
          font-size="11" fill="var(--text-muted)" font-family="'Plus Jakarta Sans',sans-serif">
          {xLabel}
        </text>
      {/if}
      {#if yLabel}
        <text x={-innerH / 2} y={-48} transform="rotate(-90)"
          text-anchor="middle" font-size="11" fill="var(--text-muted)"
          font-family="'Plus Jakarta Sans',sans-serif">{yLabel}</text>
      {/if}
    </g>
  </svg>
</div>

<Tooltip x={tooltipX} y={tooltipY} visible={tooltipVisible}>
  {#snippet children()}
    {#if hovered}
      <div style="display:flex;align-items:center;gap:7px;margin-bottom:6px">
        <span style="width:8px;height:8px;border-radius:50%;background:{hovered.color}"></span>
        <span style="font-weight:600">{hovered.label}</span>
      </div>
      <div style="display:flex;justify-content:space-between;gap:16px;font-size:11.5px;margin-bottom:2px">
        <span style="color:var(--text-muted)">{xLabel || 'X'}</span>
        <span style="font-weight:500">{xFormat(hovered.x)}</span>
      </div>
      <div style="display:flex;justify-content:space-between;gap:16px;font-size:11.5px">
        <span style="color:var(--text-muted)">{yLabel || 'Y'}</span>
        <span style="font-weight:500">{yFormat(hovered.y)}</span>
      </div>
    {/if}
  {/snippet}
</Tooltip>
