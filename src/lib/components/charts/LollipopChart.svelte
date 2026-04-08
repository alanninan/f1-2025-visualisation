<script lang="ts">
  import * as d3 from 'd3';
  import Tooltip from '$lib/components/ui/Tooltip.svelte';

  interface Lollipop {
    key: string;
    label: string;
    value: number; // positive = gained, negative = lost
    color: string;
  }

  interface Props { data: Lollipop[]; height?: number; xLabel?: string; }
  let { data, height = 300, xLabel = 'Avg. positions gained per race' }: Props = $props();

  const M = { top: 8, right: 40, bottom: 44, left: 80 };
  let containerEl: HTMLDivElement;
  let containerWidth = $state(500);
  let tooltipVisible = $state(false);
  let tooltipX = $state(0);
  let tooltipY = $state(0);
  let hovered = $state<Lollipop | null>(null);
  let mounted = $state(false);

  $effect(() => {
    const ro = new ResizeObserver(e => { containerWidth = e[0].contentRect.width || 500; });
    if (containerEl) ro.observe(containerEl);
    return () => ro.disconnect();
  });
  $effect(() => { requestAnimationFrame(() => { mounted = true; }); });

  const innerW = $derived(containerWidth - M.left - M.right);
  const innerH = $derived(height - M.top - M.bottom);

  const ext = $derived(Math.max(Math.abs(Math.min(...data.map(d => d.value))), Math.abs(Math.max(...data.map(d => d.value)))) * 1.2);

  const xScale = $derived(d3.scaleLinear().domain([-ext, ext]).range([0, innerW]).nice());
  const yScale = $derived(
    d3.scaleBand().domain(data.map(d => d.key)).range([0, innerH]).padding(0.4)
  );

  const ticks = $derived(xScale.ticks(6));
  const zero = $derived(xScale(0));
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
        <line x1={xScale(tick)} y1={0} x2={xScale(tick)} y2={innerH}
          stroke="var(--grid-line)" stroke-width="1" stroke-dasharray="3 3" />
        <text x={xScale(tick)} y={innerH + 14} text-anchor="middle"
          font-size="10.5" fill="var(--axis-color)" font-family="'Plus Jakarta Sans',sans-serif">
          {tick > 0 ? `+${tick}` : tick}
        </text>
      {/each}

      <!-- Zero line -->
      <line x1={zero} y1={0} x2={zero} y2={innerH}
        stroke="var(--border-hover)" stroke-width="1.5" />

      <!-- Lollipops -->
      {#each data as d (d.key)}
        {@const cy = (yScale(d.key) ?? 0) + yScale.bandwidth() / 2}
        {@const tx = mounted ? xScale(d.value) : zero}
        {@const isPos = d.value >= 0}
        <g
          opacity={hovered ? (hovered.key === d.key ? 1 : 0.3) : 1}
          style="transition: opacity 150ms; cursor:default"
          onmouseenter={(e) => { hovered = d; tooltipX = e.clientX; tooltipY = e.clientY; tooltipVisible = true; }}
          onmousemove={(e) => { tooltipX = e.clientX; tooltipY = e.clientY; }}
          role="presentation"
        >
          <!-- Stem -->
          <line
            x1={zero} y1={cy} x2={tx} y2={cy}
            stroke={d.color} stroke-width="2"
            style="transition: x2 500ms cubic-bezier(.4,0,.2,1)"
          />
          <!-- Head -->
          <circle
            cx={tx} cy={cy} r="5"
            fill={d.color}
            stroke="var(--bg-secondary)" stroke-width="1.5"
            style="transition: cx 500ms cubic-bezier(.4,0,.2,1)"
          />
          <!-- Label -->
          <text
            x={-8} y={cy}
            text-anchor="end" dominant-baseline="middle"
            font-size="11.5" fill="var(--text-secondary)"
            font-family="'Barlow Condensed',sans-serif" font-weight="500"
          >{d.label}</text>
          <!-- Value label -->
          <text
            x={tx + (isPos ? 10 : -10)} y={cy}
            text-anchor={isPos ? 'start' : 'end'}
            dominant-baseline="middle"
            font-size="10.5" fill={d.color} font-family="'Plus Jakarta Sans',sans-serif"
            style="transition: x 500ms cubic-bezier(.4,0,.2,1)"
          >{d.value > 0 ? `+${d.value.toFixed(1)}` : d.value.toFixed(1)}</text>
        </g>
      {/each}

      {#if xLabel}
        <text x={innerW / 2} y={innerH + 36} text-anchor="middle"
          font-size="11" fill="var(--text-muted)" font-family="'Plus Jakarta Sans',sans-serif">
          {xLabel}
        </text>
      {/if}
    </g>
  </svg>
</div>

<Tooltip x={tooltipX} y={tooltipY} visible={tooltipVisible}>
  {#snippet children()}
    {#if hovered}
      <div style="display:flex;align-items:center;gap:7px">
        <span style="width:8px;height:8px;border-radius:50%;background:{hovered.color}"></span>
        <span style="font-weight:600">{hovered.label}</span>
        <span style="color:{hovered.value >= 0 ? 'var(--positive)' : 'var(--negative)'};font-weight:500">
          {hovered.value >= 0 ? '+' : ''}{hovered.value.toFixed(2)} positions
        </span>
      </div>
    {/if}
  {/snippet}
</Tooltip>
