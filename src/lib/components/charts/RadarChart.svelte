<script lang="ts">
  import * as d3 from 'd3';

  interface RadarSeries {
    key: string;
    label: string;
    color: string;
    values: number[]; // normalized 0-1, one per axis
  }

  interface Props {
    series: RadarSeries[];
    axes: string[];
    size?: number;
  }

  let { series, axes, size = 280 }: Props = $props();

  const cx = $derived(size / 2);
  const cy = $derived(size / 2);
  const R = $derived(size * 0.38);
  const levels = 5;

  const angleSlice = $derived((Math.PI * 2) / axes.length);

  function polarPoint(angle: number, r: number): [number, number] {
    return [cx + r * Math.sin(angle), cy - r * Math.cos(angle)];
  }

  function seriesPath(vals: number[]): string {
    const pts = vals.map((v, i) => {
      const [x, y] = polarPoint(angleSlice * i, v * R);
      return `${x},${y}`;
    });
    return `M ${pts.join(' L ')} Z`;
  }

  const gridPolygons = $derived(
    Array.from({ length: levels }, (_, i) => {
      const r = R * ((i + 1) / levels);
      const pts = axes.map((_, j) => {
        const [x, y] = polarPoint(angleSlice * j, r);
        return `${x},${y}`;
      });
      return pts.join(' ');
    })
  );
</script>

<svg viewBox="0 0 {size} {size}" width={size} height={size} role="img">
  <!-- Grid polygons -->
  {#each gridPolygons as poly}
    <polygon
      points={poly}
      fill="none"
      stroke="var(--grid-line)"
      stroke-width="1"
    />
  {/each}

  <!-- Axis lines -->
  {#each axes as _, i}
    {@const [x, y] = polarPoint(angleSlice * i, R)}
    <line x1={cx} y1={cy} x2={x} y2={y} stroke="var(--border)" stroke-width="1" />
    <!-- Label -->
    {@const [lx, ly] = polarPoint(angleSlice * i, R * 1.18)}
    <text
      x={lx} y={ly}
      text-anchor="middle"
      dominant-baseline="middle"
      font-size="10.5"
      fill="var(--text-secondary)"
      font-family="'Plus Jakarta Sans',sans-serif"
    >{axes[i]}</text>
  {/each}

  <!-- Series -->
  {#each series as s (s.key)}
    <path
      d={seriesPath(s.values)}
      fill={s.color}
      fill-opacity="0.12"
      stroke={s.color}
      stroke-width="2"
    />
    {#each s.values as v, i}
      {@const [x, y] = polarPoint(angleSlice * i, v * R)}
      <circle cx={x} cy={y} r="3.5" fill={s.color} stroke="var(--bg-secondary)" stroke-width="1.5" />
    {/each}
  {/each}
</svg>
