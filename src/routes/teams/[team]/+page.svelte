<script lang="ts">
  import { page } from '$app/stores';
  import { store, getTeamColor, loadOnDemand, getRaceAbbr } from '$lib/data/index.svelte.js';
  import { onMount } from 'svelte';
  import StatCard from '$lib/components/ui/StatCard.svelte';
  import ChartContainer from '$lib/components/ui/ChartContainer.svelte';
  import LineChart from '$lib/components/charts/LineChart.svelte';
  import Tooltip from '$lib/components/ui/Tooltip.svelte';

  onMount(() => { loadOnDemand(); });

  const teamName = $derived(decodeURIComponent($page.params.team ?? ''));
  const teamColor = $derived(getTeamColor(teamName));

  const drivers = $derived(
    [...new Set(store.raceResults.filter(r => r.team === teamName).map(r => r.driver))]
  );

  const finalRound = $derived(Math.max(...store.constructors.map(e => e.round)));
  const finalEntry = $derived(
    store.constructors.filter(e => e.team === teamName && e.round === finalRound)[0]
  );
  const h2hEntry = $derived(store.h2h.find(h => h.team === teamName));

  const driverPoints = $derived(
    drivers.map(code => ({
      code,
      points: store.raceResults.filter(r => r.team === teamName && r.driver === code).reduce((s, r) => s + r.points, 0),
    })).sort((a, b) => b.points - a.points)
  );

  const totalPts = $derived(finalEntry?.cumulative_points ?? 0);
  const wins = $derived(store.raceResults.filter(r => r.team === teamName && r.position === 1).length);
  const podiums = $derived(store.raceResults.filter(r => r.team === teamName && r.position != null && (r.position ?? 99) <= 3).length);
  const position = $derived(finalEntry?.championship_position ?? '—');

  function roundLabel(r: number): string {
    const race = store.races.find(rc => rc.round === r);
    return race ? getRaceAbbr(race.name) : String(r);
  }

  const driverSeries = $derived(
    drivers.map(code => {
      let cum = 0;
      const pts = store.raceResults
        .filter(r => r.team === teamName && r.driver === code)
        .sort((a, b) => a.round - b.round)
        .map(r => { cum += r.points; return { x: r.round, y: cum }; });
      return { key: code, label: code, color: teamColor + (drivers.indexOf(code) === 0 ? '' : '99'), points: pts };
    })
  );

  const qualiH2h = $derived(h2hEntry ? {
    a: { code: h2hEntry.driver_a, wins: h2hEntry.qualifying_h2h[h2hEntry.driver_a] ?? 0 },
    b: { code: h2hEntry.driver_b, wins: h2hEntry.qualifying_h2h[h2hEntry.driver_b] ?? 0 },
    gap: h2hEntry.avg_quali_gap_sec,
  } : null);

  const raceH2h = $derived(h2hEntry ? {
    a: { code: h2hEntry.driver_a, wins: h2hEntry.race_h2h[h2hEntry.driver_a] ?? 0 },
    b: { code: h2hEntry.driver_b, wins: h2hEntry.race_h2h[h2hEntry.driver_b] ?? 0 },
  } : null);

  // Pit stop timeline data
  const COMPOUND_COLORS: Record<string, string> = {
    SOFT: '#e8002d', MEDIUM: '#ffd700', HARD: '#c8c8c8', INTERMEDIATE: '#39b54a', WET: '#0067ff',
  };

  const teamPitStops = $derived(
    store.pitStops.filter(p => drivers.includes(p.driver))
  );

  const allRounds = $derived(store.races.map(r => r.round).sort((a, b) => a - b));

  // Compound usage counts (from compound_from, excluding UNKNOWN)
  const compoundUsage = $derived.by(() => {
    const counts: Record<string, number> = {};
    for (const stop of teamPitStops) {
      const c = stop.compound_from;
      if (c && c !== 'UNKNOWN') counts[c] = (counts[c] ?? 0) + 1;
    }
    return Object.entries(counts).sort((a, b) => b[1] - a[1]);
  });

  // Reliability: per driver per round, classify status
  type Status = 'finished' | 'dnf_mechanical' | 'dnf_accident' | 'dsq' | 'dns' | 'nc';

  function classifyStatus(status: string | null | undefined, position: number | null | undefined): Status {
    if (!status && position != null) return 'finished';
    const s = (status ?? '').toLowerCase();
    if (position != null && position <= 20 && s === 'finished') return 'finished';
    if (s.includes('accident') || s.includes('collision') || s.includes('spun')) return 'dnf_accident';
    if (s.includes('dsq') || s.includes('disq')) return 'dsq';
    if (s.includes('dns')) return 'dns';
    if (position != null && position <= 20) return 'finished';
    if (s === '' || s === 'finished') return 'finished';
    return 'dnf_mechanical';
  }

  const STATUS_COLOR: Record<Status, string> = {
    finished: 'var(--positive)',
    dnf_mechanical: '#ff6b00',
    dnf_accident: 'var(--negative)',
    dsq: '#9b59b6',
    dns: '#555',
    nc: '#555',
  };
  const STATUS_LABEL: Record<Status, string> = {
    finished: 'Finished', dnf_mechanical: 'DNF (Mechanical)', dnf_accident: 'DNF (Accident)',
    dsq: 'DSQ', dns: 'DNS', nc: 'NC',
  };

  // Tooltip state
  let pitTooltip = $state({ visible: false, x: 0, y: 0, driver: '', round: 0, lap: 0, compound: '', duration: null as number | null });
  let relTooltip = $state({ visible: false, x: 0, y: 0, driver: '', round: 0, status: '' as Status, position: null as number | null });
</script>

<svelte:head><title>F1 2025 — {teamName}</title></svelte:head>

<div class="page">
  <div class="team-header" style="--tc:{teamColor}">
    <div class="color-bar"></div>
    <div class="header-inner">
      <div>
        <h1 class="team-name">{teamName}</h1>
        <div class="driver-pills">
          {#each drivers as code}
            <a href="/drivers/{code}" class="driver-chip" style="--c:{teamColor}">
              {store.drivers.find(d => d.code === code)?.full_name ?? code}
            </a>
          {/each}
        </div>
      </div>
      <a href="/teams" class="back-link">← All Teams</a>
    </div>
  </div>

  <div class="kpi-grid">
    <StatCard label="Final Position" value="P{position}" sub="Constructor Championship" accent={teamColor} />
    <StatCard label="Total Points" value={String(totalPts)} sub="Race + sprint" />
    <StatCard label="Race Wins" value={String(wins)} sub="{podiums} total podiums" />
    <StatCard
      label="Driver Split"
      value="{driverPoints[0]?.code ?? '—'} / {driverPoints[1]?.code ?? '—'}"
      sub="{driverPoints[0]?.points ?? 0} / {driverPoints[1]?.points ?? 0} pts"
      accent={teamColor}
    />
  </div>

  <!-- Driver points progression -->
  <ChartContainer title="Driver Points Progression" subtitle="Cumulative race points — both drivers">
    {#snippet children()}
      <LineChart series={driverSeries} height={260} yLabel="Points" xLabel="Round" xFormat={roundLabel} animated />
      <div class="legend-row">
        {#each driverSeries as s}
          <div class="legend-item">
            <span class="dot" style="background:{s.color}"></span>
            {s.label}
          </div>
        {/each}
      </div>
    {/snippet}
  </ChartContainer>

  <!-- H2H stats -->
  {#if qualiH2h && raceH2h}
    <div class="two-col">
      <ChartContainer title="Qualifying H2H" subtitle="Head-to-head qualifying position comparison">
        {#snippet children()}
          <div class="h2h-big">
            <div class="h2h-side">
              <div class="h2h-code">{qualiH2h.a.code}</div>
              <div class="h2h-count">{qualiH2h.a.wins}</div>
            </div>
            <div class="h2h-bar-big">
              <div class="bar-fill-a" style="width:{((qualiH2h.a.wins / (qualiH2h.a.wins + qualiH2h.b.wins || 1)) * 100).toFixed(1)}%;background:{teamColor}"></div>
              <div class="bar-fill-b" style="width:{((qualiH2h.b.wins / (qualiH2h.a.wins + qualiH2h.b.wins || 1)) * 100).toFixed(1)}%;background:{teamColor}55"></div>
            </div>
            <div class="h2h-side right">
              <div class="h2h-code">{qualiH2h.b.code}</div>
              <div class="h2h-count">{qualiH2h.b.wins}</div>
            </div>
          </div>
          {#if qualiH2h.gap != null}
            <p class="gap-note">Avg. qualifying gap: <strong>{qualiH2h.gap.toFixed(3)}s</strong></p>
          {/if}
        {/snippet}
      </ChartContainer>

      <ChartContainer title="Race H2H" subtitle="Head-to-head race finish comparison">
        {#snippet children()}
          <div class="h2h-big">
            <div class="h2h-side">
              <div class="h2h-code">{raceH2h.a.code}</div>
              <div class="h2h-count">{raceH2h.a.wins}</div>
            </div>
            <div class="h2h-bar-big">
              <div class="bar-fill-a" style="width:{((raceH2h.a.wins / (raceH2h.a.wins + raceH2h.b.wins || 1)) * 100).toFixed(1)}%;background:{teamColor}"></div>
              <div class="bar-fill-b" style="width:{((raceH2h.b.wins / (raceH2h.a.wins + raceH2h.b.wins || 1)) * 100).toFixed(1)}%;background:{teamColor}55"></div>
            </div>
            <div class="h2h-side right">
              <div class="h2h-code">{raceH2h.b.code}</div>
              <div class="h2h-count">{raceH2h.b.wins}</div>
            </div>
          </div>
        {/snippet}
      </ChartContainer>
    </div>
  {/if}

  <!-- Pit stop timeline: round × lap, dots colored by compound -->
  <ChartContainer title="Pit Stop Timeline" subtitle="Each dot = a pit stop · X = race round · Y = lap · color = tyre fitted">
    {#snippet children()}
      {#if store.pitStops.length === 0}
        <div class="no-data">Loading pit stop data…</div>
      {:else if teamPitStops.length === 0}
        <div class="no-data">No pit stop data for this team.</div>
      {:else}
        {@const PAD = { top: 24, right: 16, bottom: 32, left: 40 }}
        {@const W = 700}
        {@const H = 240}
        {@const innerW = W - PAD.left - PAD.right}
        {@const innerH = H - PAD.top - PAD.bottom}
        {@const maxRound = Math.max(...allRounds)}
        {@const xScale = (r: number) => ((r - 1) / (maxRound - 1)) * innerW}
        {@const yScale = (lap: number) => innerH - Math.min(1, (lap - 1) / 60) * innerH}
        <div class="pit-svg-wrap">
          <svg width="100%" viewBox="0 0 {W} {H}" style="overflow:visible">
            <g transform="translate({PAD.left},{PAD.top})">
              <!-- Grid -->
              {#each [10, 20, 30, 40, 50, 60] as lap}
                <line x1={0} x2={innerW} y1={yScale(lap)} y2={yScale(lap)} stroke="var(--grid-line)" />
                <text x={-6} y={yScale(lap)} dy="0.35em" text-anchor="end" font-size="9" fill="var(--axis-color)" font-family="var(--font-body)">{lap}</text>
              {/each}
              {#each allRounds as round}
                {@const x = xScale(round)}
                {#if round % 4 === 0 || round === 1 || round === maxRound}
                  <text x={x} y={innerH + 16} text-anchor="middle" font-size="9" fill="var(--axis-color)" font-family="var(--font-body)">{roundLabel(round)}</text>
                {/if}
              {/each}
              <!-- Dots -->
              {#each teamPitStops as stop}
                {#if stop.lap != null}
                  {@const cx = xScale(stop.round)}
                  {@const cy = yScale(stop.lap)}
                  {@const cc = COMPOUND_COLORS[stop.compound_to ?? ''] ?? teamColor}
                  <circle
                    {cx} {cy} r={4}
                    fill={cc}
                    opacity={0.85}
                    style="cursor:pointer"
                    onmouseenter={(e) => { pitTooltip = { visible: true, x: e.clientX, y: e.clientY, driver: stop.driver, round: stop.round, lap: stop.lap!, compound: stop.compound_to ?? '?', duration: stop.duration_sec ?? null }; }}
                    onmouseleave={() => { pitTooltip = { ...pitTooltip, visible: false }; }}
                    role="presentation"
                  />
                {/if}
              {/each}
            </g>
          </svg>
        </div>
        <!-- Compound legend -->
        <div class="compound-legend">
          {#each Object.entries(COMPOUND_COLORS) as [cmp, col]}
            <div class="cmp-item">
              <span class="cmp-dot" style="background:{col}"></span>
              <span>{cmp.slice(0, 1)}{cmp.slice(1).toLowerCase()}</span>
            </div>
          {/each}
        </div>
      {/if}
    {/snippet}
  </ChartContainer>

  <!-- Compound usage breakdown -->
  {#if compoundUsage.length > 0}
    <ChartContainer title="Compound Usage" subtitle="How many stints per tyre type across the season">
      {#snippet children()}
        {@const maxCount = Math.max(...compoundUsage.map(([, c]) => c), 1)}
        <div class="compound-bars">
          {#each compoundUsage as [cmp, count]}
            <div class="cbar-row">
              <span class="cbar-label">{cmp}</span>
              <div class="cbar-track">
                <div class="cbar-fill" style="width:{(count / maxCount * 100).toFixed(1)}%;background:{COMPOUND_COLORS[cmp] ?? teamColor}"></div>
              </div>
              <span class="cbar-count">{count}</span>
            </div>
          {/each}
        </div>
      {/snippet}
    </ChartContainer>
  {/if}

  <!-- Reliability tracker -->
  <ChartContainer title="Season Reliability" subtitle="Each cell = a race — green = finished · orange = mechanical DNF · red = accident">
    {#snippet children()}
      <div class="rel-table">
        <!-- Round headers -->
        <div class="rel-header">
          <div class="rel-driver-col"></div>
          {#each allRounds as round}
            <div class="rel-cell-head" title={roundLabel(round)}>{round}</div>
          {/each}
        </div>
        <!-- Driver rows -->
        {#each drivers as drv}
          <div class="rel-row">
            <div class="rel-driver-col">{drv}</div>
            {#each allRounds as round}
              {@const result = store.raceResults.find(r => r.driver === drv && r.round === round)}
              {#if result}
                {@const st = classifyStatus(result.status, result.position)}
                <div
                  class="rel-cell"
                  style="background:{STATUS_COLOR[st]}22;border-color:{STATUS_COLOR[st]}44"
                  onmouseenter={(e) => { relTooltip = { visible: true, x: e.clientX, y: e.clientY, driver: drv, round, status: st, position: result.position ?? null }; }}
                  onmouseleave={() => { relTooltip = { ...relTooltip, visible: false }; }}
                  title="{drv} R{round}: {STATUS_LABEL[st]}"
                  role="presentation"
                >
                  <span class="rel-dot" style="background:{STATUS_COLOR[st]}"></span>
                </div>
              {:else}
                <div class="rel-cell rel-empty"></div>
              {/if}
            {/each}
          </div>
        {/each}
      </div>
    {/snippet}
  </ChartContainer>
</div>

<Tooltip x={pitTooltip.x} y={pitTooltip.y} visible={pitTooltip.visible}>
  <strong style="font-family:var(--font-display);font-size:13px">{pitTooltip.driver}</strong>
  <div style="font-size:11px;color:var(--text-secondary)">Round {pitTooltip.round} · Lap {pitTooltip.lap}</div>
  <div style="font-size:11px;margin-top:2px">
    <span style="color:{COMPOUND_COLORS[pitTooltip.compound] ?? '#888'}">{pitTooltip.compound}</span>
  </div>
  {#if pitTooltip.duration != null}
    <div style="font-size:11px;color:var(--text-muted)">{pitTooltip.duration.toFixed(1)}s stop</div>
  {/if}
</Tooltip>

<Tooltip x={relTooltip.x} y={relTooltip.y} visible={relTooltip.visible}>
  <strong style="font-family:var(--font-display);font-size:13px">{relTooltip.driver}</strong>
  <div style="font-size:11px;color:var(--text-secondary)">Round {relTooltip.round} · {roundLabel(relTooltip.round)}</div>
  <div style="font-size:11px;margin-top:2px;color:{STATUS_COLOR[relTooltip.status]}">{STATUS_LABEL[relTooltip.status]}</div>
  {#if relTooltip.position != null}
    <div style="font-size:11px;color:var(--text-muted)">P{relTooltip.position}</div>
  {/if}
</Tooltip>

<style>
  .page { max-width: 1280px; margin: 0 auto; padding: 32px 32px 64px; display: flex; flex-direction: column; gap: 24px; }

  .team-header { background: var(--bg-secondary); border: var(--card-border); border-radius: var(--card-radius); overflow: hidden; display: flex; }
  .color-bar { width: 4px; background: var(--tc); flex-shrink: 0; }
  .header-inner { flex: 1; display: flex; align-items: center; justify-content: space-between; padding: 24px 28px; }
  .team-name { font-family: var(--font-display); font-size: 56px; font-weight: 900; letter-spacing: -0.02em; line-height: 1; }
  .driver-pills { display: flex; gap: 8px; margin-top: 8px; }
  .driver-chip {
    font-size: 12px; font-weight: 500; padding: 4px 12px;
    border: 1px solid var(--c); border-radius: 100px;
    color: var(--c); transition: background var(--transition-fast);
  }
  .driver-chip:hover { background: color-mix(in srgb, var(--c) 12%, transparent); }
  .back-link { font-size: 13px; color: var(--text-muted); transition: color var(--transition-fast); }
  .back-link:hover { color: var(--text-primary); }

  .kpi-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; }
  @media (max-width: 900px) { .kpi-grid { grid-template-columns: repeat(2, 1fr); } }

  .two-col { display: grid; grid-template-columns: 1fr 1fr; gap: 24px; }
  @media (max-width: 800px) { .two-col { grid-template-columns: 1fr; } }

  .legend-row { display: flex; gap: 12px; padding-top: 12px; border-top: 1px solid var(--border); margin-top: 12px; }
  .legend-item { display: flex; align-items: center; gap: 5px; font-size: 12px; color: var(--text-secondary); }
  .dot { width: 7px; height: 7px; border-radius: 50%; flex-shrink: 0; }

  .h2h-big { display: flex; align-items: center; gap: 16px; padding: 16px 0; }
  .h2h-side { text-align: center; width: 48px; flex-shrink: 0; }
  .h2h-code { font-size: 13px; font-weight: 700; font-family: var(--font-display); color: var(--text-primary); }
  .h2h-count { font-family: var(--font-display); font-size: 40px; font-weight: 900; letter-spacing: -0.02em; color: var(--text-primary); }
  .h2h-bar-big { flex: 1; height: 8px; background: var(--bg-tertiary); border-radius: 4px; overflow: hidden; display: flex; }
  .bar-fill-a, .bar-fill-b { height: 100%; transition: width 500ms cubic-bezier(.4,0,.2,1); }
  .gap-note { font-size: 12px; color: var(--text-muted); margin-top: 8px; }

  /* Pit stop timeline */
  .pit-svg-wrap { width: 100%; overflow-x: auto; }
  .compound-legend { display: flex; gap: 12px; margin-top: 10px; flex-wrap: wrap; }
  .cmp-item { display: flex; align-items: center; gap: 5px; font-size: 11px; color: var(--text-secondary); }
  .cmp-dot { width: 8px; height: 8px; border-radius: 50%; flex-shrink: 0; }

  /* Compound bars */
  .compound-bars { display: flex; flex-direction: column; gap: 10px; }
  .cbar-row { display: grid; grid-template-columns: 120px 1fr 40px; align-items: center; gap: 12px; }
  .cbar-label { font-size: 11px; font-weight: 700; font-family: var(--font-display); color: var(--text-secondary); }
  .cbar-track { height: 8px; background: var(--bg-tertiary); border-radius: 4px; overflow: hidden; }
  .cbar-fill { height: 100%; border-radius: 4px; transition: width 500ms cubic-bezier(.4,0,.2,1); }
  .cbar-count { font-size: 12px; font-weight: 600; color: var(--text-muted); text-align: right; font-family: var(--font-display); }

  /* Reliability tracker */
  .rel-table { overflow-x: auto; }
  .rel-header { display: flex; gap: 2px; margin-bottom: 4px; }
  .rel-driver-col { width: 36px; flex-shrink: 0; font-size: 10px; font-weight: 700; font-family: var(--font-display); color: var(--text-muted); }
  .rel-cell-head { width: 20px; flex-shrink: 0; font-size: 8px; color: var(--text-muted); text-align: center; }

  .rel-row { display: flex; align-items: center; gap: 2px; margin-bottom: 4px; }
  .rel-cell {
    width: 20px; height: 20px; flex-shrink: 0;
    border: 1px solid transparent;
    display: flex; align-items: center; justify-content: center;
    cursor: default; border-radius: 2px;
  }
  .rel-cell:hover { opacity: 0.7; }
  .rel-dot { width: 6px; height: 6px; border-radius: 50%; }
  .rel-empty { background: var(--bg-tertiary); opacity: 0.2; }

  .no-data { color: var(--text-muted); font-size: 13px; padding: 24px 0; text-align: center; }
</style>
