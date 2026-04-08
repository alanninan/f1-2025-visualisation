<script lang="ts">
  import * as d3 from 'd3';
  import Tooltip from '$lib/components/ui/Tooltip.svelte';

  interface SlopePair {
    key: string;
    label: string;
    color: string;
    from: number; // grid position
    to: number;   // finish position
  }

  interface Props { pairs: SlopePair[]; height?: number; }
  let { pairs, height = 360 }: Props = $props();

  const M = { top: 32, right: 60, bottom: 16, left: 60 };
  let containerEl: HTMLDivElement;
  let containerWidth = $state(400);
  let tooltipVisible = $state(false);
  let tooltipX = $state(0);
  let tooltipY = $state(0);
  let hovered = $state<SlopePair | null>(null);

  $effect(() => {
    const ro = new ResizeObserver(e => { containerWidth = e[0].contentRect.width || 400; });
    if (containerEl) ro.observe(containerEl);
    return () => ro.disconnect();
  });

  const innerW = $derived(containerWidth - M.left - M.right);
  const innerH = $derived(height - M.top - M.bottom);

  const maxPos = $derived(Math.max(...pairs.map(p => Math.max(p.from, p.to)), 20));
  const yScale = $derived(d3.scaleLinear().domain([1, maxPos]).range([0, innerH]));

  function opacity(key: string): number {
    if (!hovered) return 0.8;
    return hovered.key === key ? 1 : 0.15;
  }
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
      <!-- Column headers -->
      <text x={0} y={-14} text-anchor="middle" font-size="11.5"
        fill="var(--text-muted)" font-family="'Barlow Condensed',sans-serif">Grid</text>
      <text x={innerW} y={-14} text-anchor="middle" font-size="11.5"
        fill="var(--text-muted)" font-family="'Barlow Condensed',sans-serif">Finish</text>

      <!-- Lines -->
      {#each pairs as p (p.key)}
        {@const y1 = yScale(p.from)}
        {@const y2 = yScale(p.to)}
        {@const gained = p.from - p.to}
        <g
          opacity={opacity(p.key)}
          style="transition: opacity 150ms; cursor:default"
          onmouseenter={(e) => { hovered = p; tooltipX = e.clientX; tooltipY = e.clientY; tooltipVisible = true; }}
          onmousemove={(e) => { tooltipX = e.clientX; tooltipY = e.clientY; }}
          role="presentation"
        >
          <line x1={0} y1={y1} x2={innerW} y2={y2}
            stroke={p.color} stroke-width={hovered?.key === p.key ? 2.5 : 1.5} />
          <!-- Dots -->
          <circle cx={0} cy={y1} r="4" fill={p.color} stroke="var(--bg-secondary)" stroke-width="1.5" />
          <circle cx={innerW} cy={y2} r="4" fill={p.color} stroke="var(--bg-secondary)" stroke-width="1.5" />
          <!-- Left label -->
          <text x={-8} y={y1} text-anchor="end" dominant-baseline="middle"
            font-size="10.5" fill={p.color} font-family="'Barlow Condensed',sans-serif" font-weight="600">
            {p.label}
          </text>
          <!-- Right label -->
          <text x={innerW + 8} y={y2} text-anchor="start" dominant-baseline="middle"
            font-size="10.5"
            fill={gained > 0 ? 'var(--positive)' : gained < 0 ? 'var(--negative)' : p.color}
            font-family="'Barlow Condensed',sans-serif" font-weight="600">
            P{p.to} {gained > 0 ? `+${gained}` : gained < 0 ? gained : ''}
          </text>
        </g>
      {/each}

      <!-- Axis lines -->
      <line x1={0} y1={0} x2={0} y2={innerH} stroke="var(--border)" stroke-width="1.5" />
      <line x1={innerW} y1={0} x2={innerW} y2={innerH} stroke="var(--border)" stroke-width="1.5" />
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
      <div style="font-size:11.5px;color:var(--text-secondary)">
        Grid P{hovered.from} → Finish P{hovered.to}
        <span style="color:{hovered.from - hovered.to > 0 ? 'var(--positive)' : hovered.from - hovered.to < 0 ? 'var(--negative)' : 'var(--text-muted)'}">
          ({hovered.from - hovered.to > 0 ? '+' : ''}{hovered.from - hovered.to})
        </span>
      </div>
    {/if}
  {/snippet}
</Tooltip>
