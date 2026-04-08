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
    totalLaps: number;
    height?: number;
    highlightKey?: string | null;
  }

  let { series, totalLaps, height = 380, highlightKey = null }: Props = $props();

  let containerEl: HTMLDivElement;
  let containerWidth = $state(800);

  $effect(() => {
    if (!containerEl) return;
    const ro = new ResizeObserver(entries => {
      containerWidth = entries[0].contentRect.width;
    });
    ro.observe(containerEl);
    return () => ro.disconnect();
  });

  const PAD = { top: 12, right: 16, bottom: 32, left: 28 };

  const innerW = $derived(containerWidth - PAD.left - PAD.right);
  const innerH = $derived(height - PAD.top - PAD.bottom);

  const xScale = $derived(
    d3.scaleLinear()
      .domain([1, totalLaps || 1])
      .range([0, innerW])
  );

  const yScale = $derived(
    d3.scaleLinear()
      .domain([1, 20])
      .range([0, innerH])
  );

  const lineGen = $derived(
    d3.line<{ x: number; y: number }>()
      .x(d => xScale(d.x))
      .y(d => yScale(d.y))
      .curve(d3.curveStepAfter)
      .defined(d => d.y != null && d.y > 0)
  );

  // Tooltip state
  let tooltip = $state({ visible: false, x: 0, y: 0, driver: '', lap: 0, position: 0, color: '' });

  function onMouseMove(e: MouseEvent) {
    const svg = (e.currentTarget as SVGElement);
    const rect = svg.getBoundingClientRect();
    const mx = e.clientX - rect.left - PAD.left;
    const my = e.clientY - rect.top - PAD.top;

    if (mx < 0 || mx > innerW || my < 0 || my > innerH) {
      tooltip = { ...tooltip, visible: false };
      return;
    }

    const lap = Math.round(xScale.invert(mx));

    // Find the series closest to the mouse y position
    let closest: { series: Series; pt: { x: number; y: number } } | null = null;
    let minDist = Infinity;

    for (const s of series) {
      const pt = s.points.find(p => p.x === lap);
      if (!pt) continue;
      const dist = Math.abs(yScale(pt.y) - my);
      if (dist < minDist) {
        minDist = dist;
        closest = { series: s, pt };
      }
    }

    if (closest && minDist < 20) {
      tooltip = {
        visible: true,
        x: e.clientX,
        y: e.clientY,
        driver: closest.series.label,
        lap,
        position: closest.pt.y,
        color: closest.series.color,
      };
    } else {
      tooltip = { ...tooltip, visible: false };
    }
  }

  function onMouseLeave() {
    tooltip = { ...tooltip, visible: false };
  }

  // Y axis ticks: P1, P5, P10, P15, P20
  const yTicks = [1, 5, 10, 15, 20];
  // X axis ticks: every 10 laps
  const xTicks = $derived(
    d3.range(10, totalLaps + 1, 10)
  );
</script>

<div bind:this={containerEl} style="width:100%">
  {#if containerWidth > 0}
    <svg
      width={containerWidth}
      {height}
      role="img"
      onmousemove={onMouseMove}
      onmouseleave={onMouseLeave}
    >
      <g transform="translate({PAD.left},{PAD.top})">
        <!-- Grid lines -->
        {#each yTicks as tick}
          <line
            x1={0} x2={innerW}
            y1={yScale(tick)} y2={yScale(tick)}
            stroke="var(--grid-line)"
            stroke-width={tick === 1 ? 1.5 : 1}
          />
          <text
            x={-6} y={yScale(tick)}
            dy="0.35em"
            text-anchor="end"
            font-size="10"
            fill="var(--axis-color)"
            font-family="var(--font-body)"
          >P{tick}</text>
        {/each}

        <!-- X ticks -->
        {#each xTicks as lap}
          <text
            x={xScale(lap)} y={innerH + 18}
            text-anchor="middle"
            font-size="10"
            fill="var(--axis-color)"
            font-family="var(--font-body)"
          >{lap}</text>
        {/each}
        <text
          x={innerW / 2} y={innerH + 30}
          text-anchor="middle"
          font-size="10"
          fill="var(--axis-color)"
          font-family="var(--font-body)"
        >Lap</text>

        <!-- Driver lines -->
        {#each series as s}
          {@const isHighlighted = !highlightKey || highlightKey === s.key}
          <path
            d={lineGen(s.points) ?? ''}
            fill="none"
            stroke={s.color}
            stroke-width={isHighlighted ? 1.8 : 0.8}
            opacity={isHighlighted ? 0.9 : 0.15}
            stroke-linejoin="round"
          />
        {/each}

        <!-- Hover lap indicator -->
        {#if tooltip.visible}
          <line
            x1={xScale(tooltip.lap)} x2={xScale(tooltip.lap)}
            y1={0} y2={innerH}
            stroke="var(--border-hover)"
            stroke-width={1}
            pointer-events="none"
          />
        {/if}
      </g>
    </svg>
  {/if}
</div>

<Tooltip x={tooltip.x} y={tooltip.y} visible={tooltip.visible}>
  <div style="display:flex;align-items:center;gap:6px;margin-bottom:3px">
    <span style="width:8px;height:8px;border-radius:50%;background:{tooltip.color};flex-shrink:0"></span>
    <strong style="font-family:var(--font-display);font-size:13px">{tooltip.driver}</strong>
  </div>
  <div style="font-size:11px;color:var(--text-secondary)">Lap {tooltip.lap} · P{tooltip.position}</div>
</Tooltip>
