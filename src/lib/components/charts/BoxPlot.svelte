<script lang="ts">
  import * as d3 from 'd3';
  import Tooltip from '$lib/components/ui/Tooltip.svelte';
  import { formatLapTime } from '$lib/utils/format.js';

  interface BoxData {
    key: string;
    label: string;
    color: string;
    min: number;
    q1: number;
    median: number;
    q3: number;
    max: number;
    mean: number;
  }

  interface Props {
    data: BoxData[];
    height?: number;
    yLabel?: string;
    yFormat?: (v: number) => string;
    title?: string;
  }

  let { data, height = 300, yLabel = '', yFormat = formatLapTime }: Props = $props();

  const M = { top: 16, right: 16, bottom: 40, left: 72 };
  let containerEl: HTMLDivElement;
  let containerWidth = $state(500);
  let tooltipVisible = $state(false);
  let tooltipX = $state(0);
  let tooltipY = $state(0);
  let tooltipBox = $state<BoxData | null>(null);

  $effect(() => {
    const ro = new ResizeObserver(e => { containerWidth = e[0].contentRect.width || 500; });
    if (containerEl) ro.observe(containerEl);
    return () => ro.disconnect();
  });

  const innerW = $derived(containerWidth - M.left - M.right);
  const innerH = $derived(height - M.top - M.bottom);

  const allVals = $derived(data.flatMap(d => [d.min, d.max]));
  const yScale = $derived(
    d3.scaleLinear()
      .domain([Math.min(...allVals) * 0.998, Math.max(...allVals) * 1.002])
      .range([innerH, 0])
      .nice()
  );

  const xScale = $derived(
    d3.scaleBand()
      .domain(data.map(d => d.key))
      .range([0, innerW])
      .padding(0.35)
  );

  const yTicks = $derived(yScale.ticks(5));
  const boxW = $derived(xScale.bandwidth());
</script>

<div bind:this={containerEl}>
  <svg
    viewBox="0 0 {containerWidth} {height}"
    width={containerWidth}
    {height}
    onmouseleave={() => { tooltipVisible = false; }}
    role="img"
  >
    <g transform="translate({M.left},{M.top})">
      <!-- Grid -->
      {#each yTicks as tick}
        <line
          x1={0} y1={yScale(tick)} x2={innerW} y2={yScale(tick)}
          stroke="var(--grid-line)" stroke-width="1" stroke-dasharray="3 3"
        />
        <text x={-8} y={yScale(tick)} text-anchor="end" dominant-baseline="middle"
          font-size="10.5" fill="var(--axis-color)" font-family="'Plus Jakarta Sans',sans-serif">
          {yFormat(tick)}
        </text>
      {/each}

      <!-- Boxes -->
      {#each data as box (box.key)}
        {@const cx = (xScale(box.key) ?? 0) + boxW / 2}
        {@const boxOpacity = tooltipBox ? (tooltipBox.key === box.key ? 1 : 0.4) : 1}
        <g
          opacity={boxOpacity}
          style="transition: opacity 150ms; cursor: default"
          onmouseenter={(e) => { tooltipBox = box; tooltipX = e.clientX; tooltipY = e.clientY; tooltipVisible = true; }}
          onmousemove={(e) => { tooltipX = e.clientX; tooltipY = e.clientY; }}
          role="presentation"
        >
          <!-- Whisker top -->
          <line x1={cx} y1={yScale(box.max)} x2={cx} y2={yScale(box.q3)}
            stroke={box.color} stroke-width="1.5" />
          <line x1={cx - boxW * 0.15} y1={yScale(box.max)} x2={cx + boxW * 0.15} y2={yScale(box.max)}
            stroke={box.color} stroke-width="1.5" />

          <!-- IQR box -->
          <rect
            x={xScale(box.key)} y={yScale(box.q3)}
            width={boxW} height={Math.abs(yScale(box.q1) - yScale(box.q3))}
            fill={box.color} fill-opacity="0.18"
            stroke={box.color} stroke-width="1.5"
            rx="2"
          />

          <!-- Median line -->
          <line
            x1={xScale(box.key)} y1={yScale(box.median)}
            x2={(xScale(box.key) ?? 0) + boxW} y2={yScale(box.median)}
            stroke={box.color} stroke-width="2.5"
          />

          <!-- Mean dot -->
          <circle cx={cx} cy={yScale(box.mean)} r="3"
            fill={box.color} stroke="var(--bg-secondary)" stroke-width="1.5" />

          <!-- Whisker bottom -->
          <line x1={cx} y1={yScale(box.q1)} x2={cx} y2={yScale(box.min)}
            stroke={box.color} stroke-width="1.5" />
          <line x1={cx - boxW * 0.15} y1={yScale(box.min)} x2={cx + boxW * 0.15} y2={yScale(box.min)}
            stroke={box.color} stroke-width="1.5" />

          <!-- X label -->
          <text
            x={cx} y={innerH + 16}
            text-anchor="middle" font-size="11"
            fill={box.color} font-family="'Barlow Condensed',sans-serif" font-weight="600"
          >{box.label}</text>
        </g>
      {/each}

      <line x1={0} y1={0} x2={0} y2={innerH} stroke="var(--border)" stroke-width="1" />
      <line x1={0} y1={innerH} x2={innerW} y2={innerH} stroke="var(--border)" stroke-width="1" />

      {#if yLabel}
        <text x={-innerH / 2} y={-58} transform="rotate(-90)"
          text-anchor="middle" font-size="11" fill="var(--text-muted)"
          font-family="'Plus Jakarta Sans',sans-serif">{yLabel}</text>
      {/if}
    </g>
  </svg>
</div>

<Tooltip x={tooltipX} y={tooltipY} visible={tooltipVisible}>
  {#snippet children()}
    {#if tooltipBox}
      <div style="display:flex;align-items:center;gap:7px;margin-bottom:8px">
        <span style="width:8px;height:8px;border-radius:50%;background:{tooltipBox.color}"></span>
        <span style="font-weight:600;font-family:'DM Sans',sans-serif">{tooltipBox.label}</span>
      </div>
      {#each [['Max', tooltipBox.max], ['Q3', tooltipBox.q3], ['Median', tooltipBox.median], ['Mean', tooltipBox.mean], ['Q1', tooltipBox.q1], ['Min', tooltipBox.min]] as [k, v]}
        <div style="display:flex;justify-content:space-between;gap:16px;font-size:11.5px;margin-bottom:2px">
          <span style="color:var(--text-muted)">{k}</span>
          <span style="font-weight:500">{yFormat(v as number)}</span>
        </div>
      {/each}
    {/if}
  {/snippet}
</Tooltip>
