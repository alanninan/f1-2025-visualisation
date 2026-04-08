<script lang="ts">
  import * as d3 from 'd3';

  interface Props {
    round: number;
    height?: number;
    accentColor?: string;
  }

  let { round, height = 320, accentColor }: Props = $props();

  // Unique path ID per component instance (needed for mpath href reference)
  const pathId = `circuit-path-${Math.random().toString(36).slice(2)}`;

  const P = 24; // padding on each side in px

  let containerEl: HTMLDivElement;
  let containerWidth = $state(600);
  let data = $state<[number, number][] | null>(null);
  let loading = $state(false);

  $effect(() => {
    const ro = new ResizeObserver(e => {
      containerWidth = e[0].contentRect.width || 600;
    });
    if (containerEl) ro.observe(containerEl);
    return () => ro.disconnect();
  });

  $effect(() => {
    const ac = new AbortController();
    data = null;
    loading = true;
    fetch(`/data/circuits/round_${round}.json`, { signal: ac.signal })
      .then(r => (r.ok ? r.json() : null))
      .then(d => { data = d; loading = false; })
      .catch(() => { if (!ac.signal.aborted) loading = false; });
    return () => ac.abort();
  });

  // Compute all SVG geometry in one derived to avoid stale-closure issues
  const svgData = $derived.by(() => {
    if (!data || data.length < 3) return null;

    // Bounding box via loop (avoids Math.min/max spread stack issues on large arrays)
    let xMin = data[0][0], xMax = data[0][0];
    let yMin = data[0][1], yMax = data[0][1];
    for (const [x, y] of data) {
      if (x < xMin) xMin = x;
      if (x > xMax) xMax = x;
      if (y < yMin) yMin = y;
      if (y > yMax) yMax = y;
    }

    const xRange = xMax - xMin;
    const yRange = yMax - yMin;
    if (!xRange || !yRange) return null;

    // SVG height: preserve circuit aspect ratio, capped at `height` prop
    const naturalH = (containerWidth - P * 2) * (yRange / xRange) + P * 2;
    const svgH = Math.min(height, Math.max(160, naturalH));

    // Uniform scale: fit circuit inside padding box while preserving aspect ratio
    const innerW = containerWidth - P * 2;
    const innerH = svgH - P * 2;
    const s = Math.min(innerW / xRange, innerH / yRange);

    // Center within the box
    const dx = (innerW - xRange * s) / 2;
    const dy = (innerH - yRange * s) / 2;

    // GPS → SVG pixel. Y is inverted (GPS: +y = north = up; SVG: +y = down)
    const px = (gx: number) => P + dx + (gx - xMin) * s;
    const py = (gy: number) => P + dy + (yMax - gy) * s;

    // Strip the duplicate closing point Python added (curveCatmullRomClosed closes itself)
    const raw = (data[data.length - 1][0] === data[0][0] && data[data.length - 1][1] === data[0][1])
      ? data.slice(0, -1)
      : data;

    const pts: [number, number][] = raw.map(([gx, gy]) => [px(gx), py(gy)]);

    const pathD = d3.line<[number, number]>()
      .x(p => p[0])
      .y(p => p[1])
      .curve(d3.curveCatmullRomClosed)(pts) ?? '';

    return { svgH, pathD, startX: pts[0][0], startY: pts[0][1] };
  });

  const color = $derived(accentColor ?? 'var(--accent)');
</script>

<div class="wrap" bind:this={containerEl}>
  {#if loading}
    <div class="state" style="height:{height}px">
      <span class="hint">Loading circuit…</span>
    </div>
  {:else if !svgData}
    <div class="state" style="height:100px">
      <span class="hint">Circuit map unavailable</span>
    </div>
  {:else}
    <svg
      width={containerWidth}
      height={svgData.svgH}
      role="img"
      aria-label="Circuit layout"
      style="display:block"
    >
      <!-- Tarmac undertrack — thick semi-transparent surface (works on light and dark bg) -->
      <path
        d={svgData.pathD}
        fill="none"
        stroke="rgba(255,255,255,0.08)"
        stroke-width="7"
        stroke-linecap="round"
        stroke-linejoin="round"
      />
      <!-- Track centre line — thin accent color -->
      <path
        id={pathId}
        d={svgData.pathD}
        fill="none"
        stroke={color}
        stroke-width="1.5"
        stroke-linecap="round"
        stroke-linejoin="round"
        opacity="0.7"
      />
      <!-- Start/finish line marker -->
      <circle cx={svgData.startX} cy={svgData.startY} r="9" fill={color} opacity="0.18" />
      <circle cx={svgData.startX} cy={svgData.startY} r="4.5" fill={color} />
      <!-- Racing dot — travels the circuit continuously -->
      <circle r="3.5" fill={color} opacity="0.9">
        <animateMotion dur="7s" repeatCount="indefinite" rotate="auto">
          <mpath href="#{pathId}" />
        </animateMotion>
      </circle>
    </svg>
  {/if}
</div>

<style>
  .wrap { width: 100%; }

  .state {
    display: flex;
    align-items: center;
    justify-content: center;
  }

  .hint {
    font-family: var(--font-body);
    font-size: 10px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    color: var(--text-muted);
  }
</style>
