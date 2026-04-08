<script lang="ts">
  import * as d3 from 'd3';
  import Tooltip from '$lib/components/ui/Tooltip.svelte';

  interface Bar {
    key: string;
    label: string;
    value: number;
    color: string;
    subLabel?: string;
  }

  interface Props {
    bars: Bar[];
    height?: number;
    horizontal?: boolean;
    xLabel?: string;
    yLabel?: string;
    yFormat?: (v: number) => string;
    maxVal?: number;
    animate?: boolean;
  }

  let {
    bars,
    height = 300,
    horizontal = true,
    xLabel = '',
    yLabel = '',
    yFormat = String,
    maxVal,
    animate = true,
  }: Props = $props();

  const M = $derived({ top: 16, right: 24, bottom: horizontal ? 16 : 44, left: horizontal ? 100 : 44 });
  let containerEl: HTMLDivElement;
  let containerWidth = $state(500);
  let tooltipVisible = $state(false);
  let tooltipX = $state(0);
  let tooltipY = $state(0);
  let hovered = $state<Bar | null>(null);
  let mounted = $state(false);

  $effect(() => {
    const ro = new ResizeObserver(e => { containerWidth = e[0].contentRect.width || 500; });
    if (containerEl) ro.observe(containerEl);
    return () => ro.disconnect();
  });

  $effect(() => {
    requestAnimationFrame(() => { mounted = true; });
  });

  const innerW = $derived(containerWidth - M.left - M.right);
  const innerH = $derived(height - M.top - M.bottom);

  const max = $derived(maxVal ?? Math.max(...bars.map(b => b.value)));

  const valScale = $derived(
    d3.scaleLinear().domain([0, max * 1.05]).range(horizontal ? [0, innerW] : [innerH, 0]).nice()
  );
  const keyScale = $derived(
    d3.scaleBand()
      .domain(bars.map(b => b.key))
      .range(horizontal ? [0, innerH] : [0, innerW])
      .padding(0.28)
  );

  const ticks = $derived(valScale.ticks(5));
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
      {#if horizontal}
        <!-- Vertical grid lines -->
        {#each ticks as tick}
          <line x1={valScale(tick)} y1={0} x2={valScale(tick)} y2={innerH}
            stroke="var(--grid-line)" stroke-width="1" stroke-dasharray="3 3" />
          <text x={valScale(tick)} y={innerH + 14} text-anchor="middle"
            font-size="10.5" fill="var(--axis-color)" font-family="'Plus Jakarta Sans',sans-serif">
            {yFormat(tick)}
          </text>
        {/each}

        {#each bars as bar (bar.key)}
          {@const bw = keyScale.bandwidth()}
          {@const by = keyScale(bar.key) ?? 0}
          {@const targetW = valScale(bar.value)}
          <g
            onmouseenter={(e) => { hovered = bar; tooltipX = e.clientX; tooltipY = e.clientY; tooltipVisible = true; }}
            onmousemove={(e) => { tooltipX = e.clientX; tooltipY = e.clientY; }}
            role="presentation"
          >
            <!-- Label -->
            <text x={-8} y={by + bw / 2} text-anchor="end" dominant-baseline="middle"
              font-size="11.5" fill={hovered?.key === bar.key ? 'var(--text-primary)' : 'var(--text-secondary)'}
              font-family="'Barlow Condensed',sans-serif" font-weight="500"
              style="transition: fill 120ms">
              {bar.label}
            </text>
            <!-- Bar -->
            <rect
              x={0} y={by}
              width={mounted ? Math.max(0, targetW) : 0}
              height={bw}
              fill={bar.color}
              fill-opacity={hovered ? (hovered.key === bar.key ? 0.9 : 0.25) : 0.72}
              rx={2}
              style={animate ? 'transition: width 600ms cubic-bezier(.4,0,.2,1), fill-opacity 150ms' : 'transition: fill-opacity 150ms'}
            />
            <!-- Value label -->
            {#if mounted}
              <text
                x={Math.max(0, targetW) + 5} y={by + bw / 2}
                dominant-baseline="middle" font-size="10.5"
                fill={bar.color} font-family="'Plus Jakarta Sans',sans-serif"
                opacity={hovered ? (hovered.key === bar.key ? 1 : 0.3) : 0.8}
                style="transition: opacity 150ms"
              >{yFormat(bar.value)}</text>
            {/if}
          </g>
        {/each}

        <line x1={0} y1={0} x2={0} y2={innerH} stroke="var(--border)" stroke-width="1" />
      {:else}
        <!-- Vertical bars -->
        {#each bars as bar (bar.key)}
          {@const bw = keyScale.bandwidth()}
          {@const bx = keyScale(bar.key) ?? 0}
          {@const bh = mounted ? innerH - valScale(bar.value) : 0}
          <g
            onmouseenter={(e) => { hovered = bar; tooltipX = e.clientX; tooltipY = e.clientY; tooltipVisible = true; }}
            onmousemove={(e) => { tooltipX = e.clientX; tooltipY = e.clientY; }}
            role="presentation"
          >
            <rect
              x={bx} y={valScale(bar.value)}
              width={bw} height={bh}
              fill={bar.color}
              fill-opacity={hovered ? (hovered.key === bar.key ? 0.9 : 0.25) : 0.72}
              rx={2}
              style={animate ? 'transition: height 600ms cubic-bezier(.4,0,.2,1), y 600ms cubic-bezier(.4,0,.2,1), fill-opacity 150ms' : ''}
            />
            <text x={bx + bw / 2} y={innerH + 14} text-anchor="middle"
              font-size="11" fill={bar.color} font-family="'Barlow Condensed',sans-serif" font-weight="500">
              {bar.label}
            </text>
          </g>
        {/each}
        {#each ticks as tick}
          <line x1={0} y1={valScale(tick)} x2={innerW} y2={valScale(tick)}
            stroke="var(--grid-line)" stroke-width="1" stroke-dasharray="3 3" />
          <text x={-6} y={valScale(tick)} text-anchor="end" dominant-baseline="middle"
            font-size="10.5" fill="var(--axis-color)" font-family="'Plus Jakarta Sans',sans-serif">
            {yFormat(tick)}
          </text>
        {/each}
        <line x1={0} y1={0} x2={0} y2={innerH} stroke="var(--border)" stroke-width="1" />
        <line x1={0} y1={innerH} x2={innerW} y2={innerH} stroke="var(--border)" stroke-width="1" />
      {/if}
    </g>
  </svg>
</div>

<Tooltip x={tooltipX} y={tooltipY} visible={tooltipVisible}>
  {#snippet children()}
    {#if hovered}
      <div style="display:flex;align-items:center;gap:7px;margin-bottom:4px">
        <span style="width:8px;height:8px;border-radius:50%;background:{hovered.color}"></span>
        <span style="font-weight:600">{hovered.label}</span>
      </div>
      <div style="font-size:12px;color:var(--text-secondary)">{yFormat(hovered.value)}</div>
      {#if hovered.subLabel}
        <div style="font-size:11px;color:var(--text-muted);margin-top:2px">{hovered.subLabel}</div>
      {/if}
    {/if}
  {/snippet}
</Tooltip>
