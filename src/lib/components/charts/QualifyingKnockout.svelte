<script lang="ts">
  import * as d3 from 'd3';
  import type { QualifyingResult } from '$lib/data/index.svelte.js';
  import Tooltip from '$lib/components/ui/Tooltip.svelte';

  interface Props {
    qualifying: QualifyingResult[];
    colors: Record<string, string>;       // driver code → team color
    driverNames: Record<string, string>;  // driver code → full name
    height?: number;
  }

  let { qualifying, colors, driverNames, height = 320 }: Props = $props();

  const Q1_CUTOFF = 15; // top 15 survive Q1
  const Q2_CUTOFF = 10; // top 10 survive Q2

  interface DriverQ {
    driver: string;
    q1: number | null;
    q2: number | null;
    q3: number | null;
    q1_rank: number;
    q2_rank: number;
    q3_rank: number;
    eliminated_in: 'Q1' | 'Q2' | null;
    color: string;
    name: string;
  }

  const drivers = $derived.by<DriverQ[]>(() => {
    const q1Times = qualifying
      .filter(q => q.q1_sec != null)
      .sort((a, b) => (a.q1_sec ?? 999) - (b.q1_sec ?? 999));
    const q2Times = qualifying
      .filter(q => q.q2_sec != null)
      .sort((a, b) => (a.q2_sec ?? 999) - (b.q2_sec ?? 999));
    const q3Times = qualifying
      .filter(q => q.q3_sec != null)
      .sort((a, b) => (a.q3_sec ?? 999) - (b.q3_sec ?? 999));

    const q1Rank = new Map(q1Times.map((q, i) => [q.driver, i + 1]));
    const q2Rank = new Map(q2Times.map((q, i) => [q.driver, i + 1]));
    const q3Rank = new Map(q3Times.map((q, i) => [q.driver, i + 1]));

    return qualifying.map(q => ({
      driver: q.driver,
      q1: q.q1_sec,
      q2: q.q2_sec,
      q3: q.q3_sec,
      q1_rank: q1Rank.get(q.driver) ?? 99,
      q2_rank: q2Rank.get(q.driver) ?? 99,
      q3_rank: q3Rank.get(q.driver) ?? 99,
      eliminated_in: ((q.q2_sec == null && q.q1_sec != null) ? 'Q1'
        : (q.q2_sec != null && q.q3_sec == null) ? 'Q2'
        : null) as 'Q1' | 'Q2' | null,
      color: colors[q.driver] ?? '#9498AD',
      name: driverNames[q.driver] ?? q.driver,
    })).sort((a, b) => (a.q1 ?? 999) - (b.q1 ?? 999));
  });

  const q1Cutoff = $derived.by<number | null>(() => {
    const sorted = drivers.filter(d => d.q1 != null).sort((a, b) => (a.q1 ?? 999) - (b.q1 ?? 999));
    return sorted[Q1_CUTOFF - 1]?.q1 ?? null;
  });

  const q2Cutoff = $derived.by<number | null>(() => {
    const sorted = drivers.filter(d => d.q2 != null).sort((a, b) => (a.q2 ?? 999) - (b.q2 ?? 999));
    return sorted[Q2_CUTOFF - 1]?.q2 ?? null;
  });

  let containerEl: HTMLDivElement;
  let containerWidth = $state(800);

  $effect(() => {
    if (!containerEl) return;
    const ro = new ResizeObserver(e => { containerWidth = e[0].contentRect.width; });
    ro.observe(containerEl);
    return () => ro.disconnect();
  });

  const PAD = { top: 20, right: 16, bottom: 16, left: 16 };
  const colW = $derived(Math.floor((containerWidth - PAD.left - PAD.right) / 3));
  const innerH = $derived(height - PAD.top - PAD.bottom);

  function makeScale(times: (number | null)[], rangeMax: number) {
    const valid = times.filter((t): t is number => t != null);
    if (valid.length === 0) return d3.scaleLinear().domain([0, 1]).range([0, rangeMax]);
    const ext = d3.extent(valid) as [number, number];
    const pad = (ext[1] - ext[0]) * 0.15 || 0.5;
    return d3.scaleLinear().domain([ext[0] - pad, ext[1] + pad]).range([0, rangeMax]);
  }

  const q1Scale = $derived(makeScale(drivers.map(d => d.q1), innerH));
  const q2Scale = $derived(makeScale(drivers.filter(d => d.q2 != null).map(d => d.q2), innerH));
  const q3Scale = $derived(makeScale(drivers.filter(d => d.q3 != null).map(d => d.q3), innerH));

  // Tooltip
  let tooltip = $state({ visible: false, x: 0, y: 0, driver: '', time: 0, gap: null as number | null, eliminated: false, color: '' });

  function onDotEnter(e: MouseEvent, d: DriverQ, stage: 'q1' | 'q2' | 'q3', cutoff: number | null) {
    const t = d[stage];
    const gap = (t != null && cutoff != null) ? parseFloat((t - cutoff).toFixed(3)) : null;
    const elim = (stage === 'q1' && d.eliminated_in === 'Q1') || (stage === 'q2' && d.eliminated_in === 'Q2');
    tooltip = { visible: true, x: e.clientX, y: e.clientY, driver: d.name, time: t ?? 0, gap, eliminated: elim, color: d.color };
  }

  function onDotLeave() { tooltip = { ...tooltip, visible: false }; }

  function formatTime(sec: number): string {
    const m = Math.floor(sec / 60);
    const s = (sec % 60).toFixed(3);
    return `${m}:${s.padStart(6, '0')}`;
  }

  type ColDef = { label: string; key: 'q1' | 'q2' | 'q3'; cutoff: number | null };
</script>

<div bind:this={containerEl} style="width:100%">
  {#if containerWidth > 0 && drivers.length > 0}
    {@const columns: ColDef[] = [
      { label: 'Q1', key: 'q1', cutoff: q1Cutoff },
      { label: 'Q2', key: 'q2', cutoff: q2Cutoff },
      { label: 'Q3', key: 'q3', cutoff: null },
    ]}
    <svg width={containerWidth} {height} role="img">
      <g transform="translate({PAD.left},{PAD.top})">
        {#each columns as col, ci}
          {@const cx = ci * colW}
          {@const scale = ci === 0 ? q1Scale : ci === 1 ? q2Scale : q3Scale}

          <text x={cx + colW / 2} y={-6} text-anchor="middle" font-size="11" font-weight="700"
            font-family="var(--font-display)" fill="var(--text-muted)" letter-spacing="0.06em">
            {col.label}
          </text>

          <line x1={cx + colW / 2} x2={cx + colW / 2} y1={0} y2={innerH}
            stroke="var(--grid-line)" stroke-width={1} />

          {#if col.cutoff != null}
            {@const cy = scale(col.cutoff)}
            <line x1={cx + 8} x2={cx + colW - 8} y1={cy} y2={cy}
              stroke="var(--accent)" stroke-width={1} stroke-dasharray="4 3" opacity={0.7} />
            <text x={cx + colW - 6} y={cy - 5} text-anchor="end" font-size="9"
              fill="var(--accent)" font-family="var(--font-body)">cutoff</text>
          {/if}

          {#each drivers as d}
            {@const t = d[col.key]}
            {#if t != null}
              {@const dotY = scale(t)}
              {@const isElim = col.key === 'q1' ? d.eliminated_in === 'Q1' : col.key === 'q2' ? d.eliminated_in === 'Q2' : false}
              <circle cx={cx + colW / 2} cy={dotY} r={5}
                fill={d.color} opacity={isElim ? 0.2 : 0.9}
                style="cursor:pointer"
                onmouseenter={(e) => onDotEnter(e, d, col.key, col.cutoff)}
                onmouseleave={onDotLeave}
                role="presentation"
              />
              <text
                x={cx + colW / 2 + (ci === 1 ? -10 : 10)} y={dotY} dy="0.35em"
                text-anchor={ci === 1 ? 'end' : 'start'}
                font-size="9" font-family="var(--font-display)"
                fill={d.color} opacity={isElim ? 0.3 : 0.85}
                pointer-events="none"
              >{d.driver}</text>
            {/if}
          {/each}
        {/each}
      </g>
    </svg>
  {:else if drivers.length === 0}
    <div style="padding:24px;color:var(--text-muted);font-size:13px">No qualifying data for this round.</div>
  {/if}
</div>

<Tooltip x={tooltip.x} y={tooltip.y} visible={tooltip.visible}>
  <div style="display:flex;align-items:center;gap:6px;margin-bottom:4px">
    <span style="width:8px;height:8px;border-radius:50%;background:{tooltip.color};flex-shrink:0"></span>
    <strong style="font-family:var(--font-display);font-size:13px">{tooltip.driver}</strong>
  </div>
  <div style="font-size:11px;color:var(--text-secondary)">{formatTime(tooltip.time)}</div>
  {#if tooltip.gap != null}
    <div style="font-size:11px;color:{tooltip.gap <= 0 ? 'var(--positive)' : tooltip.eliminated ? 'var(--negative)' : 'var(--text-secondary)'}">
      {tooltip.gap >= 0 ? '+' : ''}{tooltip.gap.toFixed(3)}s to cutoff
    </div>
  {/if}
  {#if tooltip.eliminated}
    <div style="font-size:10px;color:var(--negative);margin-top:2px">Eliminated</div>
  {/if}
</Tooltip>
