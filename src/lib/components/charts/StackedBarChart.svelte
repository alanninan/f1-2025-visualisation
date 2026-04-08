<script lang="ts">
  import * as d3 from 'd3';
  import Tooltip from '$lib/components/ui/Tooltip.svelte';

  interface Segment { label: string; value: number; color: string }
  interface GroupedBar { key: string; label: string; segments: Segment[] }

  interface Props {
    bars: GroupedBar[];
    height?: number;
    yLabel?: string;
    yFormat?: (v: number) => string;
  }

  let { bars, height = 320, yLabel = '', yFormat = String }: Props = $props();

  const M = { top: 16, right: 24, bottom: 48, left: 56 };
  let containerEl: HTMLDivElement;
  let containerWidth = $state(600);
  let mounted = $state(false);
  let tooltipVisible = $state(false);
  let tooltipX = $state(0);
  let tooltipY = $state(0);
  let hovered = $state<{ bar: GroupedBar; seg: Segment } | null>(null);

  $effect(() => {
    const ro = new ResizeObserver(e => { containerWidth = e[0].contentRect.width || 600; });
    if (containerEl) ro.observe(containerEl);
    return () => ro.disconnect();
  });
  $effect(() => { requestAnimationFrame(() => { mounted = true; }); });

  const innerW = $derived(containerWidth - M.left - M.right);
  const innerH = $derived(height - M.top - M.bottom);

  const maxTotal = $derived(Math.max(...bars.map(b => b.segments.reduce((s, sg) => s + sg.value, 0))));
  const yScale = $derived(d3.scaleLinear().domain([0, maxTotal * 1.05]).range([innerH, 0]).nice());
  const xScale = $derived(d3.scaleBand().domain(bars.map(b => b.key)).range([0, innerW]).padding(0.28));
  const ticks = $derived(yScale.ticks(5));

  // Pre-compute stacked rects per bar
  type Rect = { y0: number; y1: number; seg: Segment };
  const stackedRects = $derived(
    bars.map(bar => {
      let cum = 0;
      const rects: Rect[] = bar.segments.map(seg => {
        const r = { y0: cum, y1: cum + seg.value, seg };
        cum += seg.value;
        return r;
      });
      return { ...bar, rects };
    })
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
      {#each ticks as tick}
        <line x1={0} y1={yScale(tick)} x2={innerW} y2={yScale(tick)}
          stroke="var(--grid-line)" stroke-width="1" stroke-dasharray="3 3" />
        <text x={-8} y={yScale(tick)} text-anchor="end" dominant-baseline="middle"
          font-size="10.5" fill="var(--axis-color)" font-family="'Plus Jakarta Sans',sans-serif">
          {yFormat(tick)}
        </text>
      {/each}

      <!-- Bars -->
      {#each stackedRects as bar}
        {@const bx = xScale(bar.key) ?? 0}
        {@const bw = xScale.bandwidth()}
        {#each bar.rects as rect}
          {@const targetY = yScale(rect.y1)}
          {@const targetH = Math.abs(yScale(rect.y0) - yScale(rect.y1))}
          <rect
            x={bx}
            y={mounted ? targetY : innerH}
            width={bw}
            height={mounted ? targetH : 0}
            fill={rect.seg.color}
            fill-opacity={hovered ? (hovered.bar.key === bar.key ? 0.85 : 0.2) : 0.75}
            rx={rect === bar.rects[bar.rects.length - 1] ? 2 : 0}
            style="transition: y 600ms cubic-bezier(.4,0,.2,1), height 600ms cubic-bezier(.4,0,.2,1), fill-opacity 150ms; cursor:default"
            onmouseenter={(e) => { hovered = { bar, seg: rect.seg }; tooltipX = e.clientX; tooltipY = e.clientY; tooltipVisible = true; }}
            onmousemove={(e) => { tooltipX = e.clientX; tooltipY = e.clientY; }}
            role="presentation"
          />
        {/each}
        <!-- X label -->
        <text x={bx + bw / 2} y={innerH + 16} text-anchor="middle"
          font-size="11" fill="var(--text-secondary)" font-family="'Barlow Condensed',sans-serif" font-weight="500">
          {bar.label}
        </text>
      {/each}

      <line x1={0} y1={0} x2={0} y2={innerH} stroke="var(--border)" stroke-width="1" />
      <line x1={0} y1={innerH} x2={innerW} y2={innerH} stroke="var(--border)" stroke-width="1" />

      {#if yLabel}
        <text x={-innerH / 2} y={-44} transform="rotate(-90)"
          text-anchor="middle" font-size="11" fill="var(--text-muted)"
          font-family="'Plus Jakarta Sans',sans-serif">{yLabel}</text>
      {/if}
    </g>
  </svg>
</div>

<Tooltip x={tooltipX} y={tooltipY} visible={tooltipVisible}>
  {#snippet children()}
    {#if hovered}
      <div style="font-weight:600;margin-bottom:6px">{hovered.bar.label}</div>
      {#each hovered.bar.segments as seg}
        <div style="display:flex;align-items:center;gap:7px;margin-bottom:3px">
          <span style="width:8px;height:8px;border-radius:50%;background:{seg.color}"></span>
          <span style="color:var(--text-secondary);flex:1">{seg.label}</span>
          <span style="font-weight:600">{yFormat(seg.value)}</span>
        </div>
      {/each}
      <div style="border-top:1px solid var(--border);margin-top:6px;padding-top:6px;font-size:11.5px">
        Total: <strong>{yFormat(hovered.bar.segments.reduce((s, sg) => s + sg.value, 0))}</strong>
      </div>
    {/if}
  {/snippet}
</Tooltip>
