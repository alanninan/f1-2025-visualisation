<script lang="ts">
  import { store, getTeamColor, TEAM_COLORS, getRaceAbbr, loadOnDemand } from '$lib/data/index.svelte.js';
  import { onMount } from 'svelte';
  import ChartContainer from '$lib/components/ui/ChartContainer.svelte';
  import LineChart from '$lib/components/charts/LineChart.svelte';
  import StackedBarChart from '$lib/components/charts/StackedBarChart.svelte';

  onMount(() => { loadOnDemand(); });

  const ALL_TEAMS = Object.keys(TEAM_COLORS);

  const finalRound = $derived(Math.max(...store.constructors.map(e => e.round)));

  const finalConstructors = $derived(
    store.constructors
      .filter(e => e.round === finalRound)
      .sort((a, b) => a.championship_position - b.championship_position)
  );

  // Constructor championship lines — all teams
  let hoveredTeam = $state<string | null>(null);

  const constructorSeries = $derived(
    ALL_TEAMS.map(team => {
      const pts = store.constructors
        .filter(e => e.team === team)
        .sort((a, b) => a.round - b.round)
        .map(e => ({ x: e.round, y: e.cumulative_points }));
      return { key: team, label: team, color: getTeamColor(team), points: pts };
    }).filter(s => s.points.length > 0)
      .sort((a, b) => {
        const aMax = Math.max(...a.points.map(p => p.y));
        const bMax = Math.max(...b.points.map(p => p.y));
        return bMax - aMax;
      })
  );

  function roundLabel(r: number): string {
    const race = store.races.find(rc => rc.round === r);
    return race ? getRaceAbbr(race.name) : String(r);
  }

  // Stacked bar: team total split by driver contribution
  const teamDriverBars = $derived(
    finalConstructors.map(team => {
      const drivers = [...new Set(
        store.raceResults.filter(r => r.team === team.team).map(r => r.driver)
      )];
      const segments = drivers.map((code, i) => {
        const pts = store.raceResults
          .filter(r => r.team === team.team && r.driver === code)
          .reduce((s, r) => s + r.points, 0);
        // Slightly different shades within team color
        const base = getTeamColor(team.team);
        return { label: code, value: pts, color: i === 0 ? base : base + 'aa' };
      }).sort((a, b) => b.value - a.value);
      return { key: team.team, label: team.team.split(' ')[0], segments };
    })
  );

  // Pit stop strategy per team — average stop count and avg pit lap
  const pitStrategyByTeam = $derived.by(() => {
    return finalConstructors.map(entry => {
      const team = entry.team;
      const drivers = [...new Set(store.raceResults.filter(r => r.team === team).map(r => r.driver))];
      const stops = store.pitStops.filter(p => drivers.includes(p.driver));
      const avgStops = drivers.length > 0
        ? store.races.map(race => {
            const stopsInRace = stops.filter(s => s.round === race.round);
            return stopsInRace.length > 0 ? stopsInRace.length / drivers.filter(d => store.raceResults.some(r => r.driver === d && r.round === race.round)).length : 0;
          }).filter(v => v > 0)
        : [];
      const avgStopCount = avgStops.length > 0 ? avgStops.reduce((a, b) => a + b, 0) / avgStops.length : 0;

      // Compound preference
      const compoundCounts: Record<string, number> = {};
      for (const s of stops) {
        const c = s.compound_from ?? 'UNKNOWN';
        compoundCounts[c] = (compoundCounts[c] ?? 0) + 1;
      }
      const topCompounds = Object.entries(compoundCounts)
        .sort((a, b) => b[1] - a[1])
        .slice(0, 3);
      const totalStops = Object.values(compoundCounts).reduce((a, b) => a + b, 0) || 1;

      return { team, color: getTeamColor(team), avgStopCount, topCompounds, totalStops };
    });
  });
</script>

<svelte:head><title>F1 2025 — Teams</title></svelte:head>

<div class="page">
  <div class="page-header">
    <div>
      <h1 class="page-title">Constructor Championship</h1>
      <p class="page-sub">Team-by-team season analysis</p>
    </div>
  </div>

  <!-- Constructor standings quick-view -->
  <div class="constructor-grid">
    {#each finalConstructors as entry}
      <a href="/teams/{encodeURIComponent(entry.team)}" class="team-card">
        <div class="team-bar" style="background:{getTeamColor(entry.team)}"></div>
        <div class="team-info">
          <span class="team-pos">P{entry.championship_position}</span>
          <span class="team-name">{entry.team}</span>
          <span class="team-pts tabular">{entry.cumulative_points} pts</span>
        </div>
      </a>
    {/each}
  </div>

  <!-- All-team progression -->
  <ChartContainer
    title="Points Progression — All Teams"
    subtitle="Hover a team name to highlight"
  >
    {#snippet children()}
      <LineChart
        series={constructorSeries}
        height={320}
        yLabel="Points"
        xLabel="Round"
        xFormat={roundLabel}
        highlightKey={hoveredTeam}
        animated
      />
      <div class="legend-row">
        {#each constructorSeries as s}
          <button
            class="legend-btn"
            class:active={hoveredTeam === s.key}
            onmouseenter={() => hoveredTeam = s.key}
            onmouseleave={() => hoveredTeam = null}
          >
            <span class="dot" style="background:{s.color}"></span>
            {s.label.split(' ')[0]}
          </button>
        {/each}
      </div>
    {/snippet}
  </ChartContainer>

  <!-- Stacked bar: driver contributions -->
  <ChartContainer
    title="Team Points — Driver Contributions"
    subtitle="Stacked bars show each driver's points share"
  >
    {#snippet children()}
      <StackedBarChart bars={teamDriverBars} height={340} yLabel="Points" yFormat={String} />
    {/snippet}
  </ChartContainer>

  <!-- Pit stop strategy overview -->
  <ChartContainer
    title="Pit Stop Strategy"
    subtitle="Stacked bars = proportion of stops on each compound · dot = avg stops per race"
  >
    {#snippet children()}
      {#if store.pitStops.length > 0}
        {@const COMPOUNDS = ['SOFT', 'MEDIUM', 'HARD', 'INTERMEDIATE', 'WET']}
        {@const CMP_COLORS: Record<string, string> = { SOFT: '#e8002d', MEDIUM: '#c8a800', HARD: '#c8c8c8', INTERMEDIATE: '#39b54a', WET: '#0067ff' }}
        {@const PAD = { top: 12, right: 60, bottom: 40, left: 120 }}
        {@const BAR_H = 22}
        {@const GAP = 8}
        {@const chartH = PAD.top + pitStrategyByTeam.length * (BAR_H + GAP) + PAD.bottom}
        {@const chartW = 700}
        {@const innerW = chartW - PAD.left - PAD.right}
        {@const maxAvg = Math.max(...pitStrategyByTeam.map(t => t.avgStopCount), 2)}
        <svg width="100%" viewBox="0 0 {chartW} {chartH}" style="overflow:visible">
          <g transform="translate({PAD.left},{PAD.top})">
            <!-- X axis labels (0-100%) -->
            {#each [0, 25, 50, 75, 100] as pct}
              <line x1={innerW * pct / 100} x2={innerW * pct / 100} y1={0} y2={pitStrategyByTeam.length * (BAR_H + GAP) - GAP} stroke="var(--grid-line)" />
              <text x={innerW * pct / 100} y={pitStrategyByTeam.length * (BAR_H + GAP) + 14} text-anchor="middle" font-size="9" fill="var(--axis-color)" font-family="var(--font-body)">{pct}%</text>
            {/each}
            <text x={innerW / 2} y={pitStrategyByTeam.length * (BAR_H + GAP) + 28} text-anchor="middle" font-size="9" fill="var(--axis-color)" font-family="var(--font-body)">Share of pit stops by compound</text>

            {#each pitStrategyByTeam as t, i}
              {@const y = i * (BAR_H + GAP)}
              {@const compoundMap = Object.fromEntries(t.topCompounds)}
              {@const total = t.totalStops || 1}
              {@const segments = (() => {
                let xOff = 0;
                return COMPOUNDS.filter(c => compoundMap[c]).map(c => {
                  const w = (compoundMap[c] / total) * innerW;
                  const seg = { cmp: c, x: xOff, w, pct: ((compoundMap[c] / total) * 100).toFixed(0) };
                  xOff += w;
                  return seg;
                });
              })()}
              <!-- Team label -->
              <text x={-8} y={y + BAR_H / 2} dy="0.35em" text-anchor="end" font-size="11" font-weight="600" fill={t.color} font-family="var(--font-display)">{t.team.split(' ')[0]}</text>

              <!-- Stacked compound bars -->
              {#each segments as seg}
                <rect x={seg.x} {y} width={seg.w} height={BAR_H} fill={CMP_COLORS[seg.cmp]} opacity={0.85}>
                  <title>{seg.cmp}: {seg.pct}%</title>
                </rect>
                {#if seg.w > 24}
                  <text x={seg.x + seg.w / 2} y={y + BAR_H / 2} dy="0.35em" text-anchor="middle" font-size="8.5" font-weight="700" fill={seg.cmp === 'HARD' ? '#333' : '#fff'} font-family="var(--font-display)">{seg.pct}%</text>
                {/if}
              {/each}

              <!-- Avg stops/race label on right -->
              <text x={innerW + 8} y={y + BAR_H / 2} dy="0.35em" font-size="10" font-weight="700" fill="var(--text-secondary)" font-family="var(--font-display)">{t.avgStopCount.toFixed(1)}×</text>
            {/each}
          </g>
        </svg>
        <!-- Compound legend -->
        <div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:8px">
          {#each COMPOUNDS as cmp}
            <div style="display:flex;align-items:center;gap:5px;font-size:11px;color:var(--text-secondary)">
              <span style="width:10px;height:10px;background:{CMP_COLORS[cmp]};flex-shrink:0"></span>
              {cmp.slice(0,1)}{cmp.slice(1).toLowerCase()}
            </div>
          {/each}
          <span style="margin-left:auto;font-size:10px;color:var(--text-muted)">Right label = avg stops/race</span>
        </div>
      {:else}
        <div class="no-data">Loading pit stop data…</div>
      {/if}
    {/snippet}
  </ChartContainer>

  <!-- Teammate qualifying gap from h2h data -->
  <ChartContainer
    title="Teammate Qualifying Gap"
    subtitle="Average qualifying time delta between teammates"
  >
    {#snippet children()}
      <div class="h2h-table">
        {#each [...store.h2h].sort((a, b) => (b.avg_quali_gap_sec ?? 0) - (a.avg_quali_gap_sec ?? 0)) as h2h}
          {@const teamColor = getTeamColor(h2h.team)}
          {@const totalA = h2h.total_points[h2h.driver_a] ?? 0}
          {@const totalB = h2h.total_points[h2h.driver_b] ?? 0}
          {@const qualiA = h2h.qualifying_h2h[h2h.driver_a] ?? 0}
          {@const qualiB = h2h.qualifying_h2h[h2h.driver_b] ?? 0}
          {@const qualiTotal = qualiA + qualiB || 1}
          {@const raceA = h2h.race_h2h[h2h.driver_a] ?? 0}
          {@const raceB = h2h.race_h2h[h2h.driver_b] ?? 0}
          {@const raceTotal = raceA + raceB || 1}
          <a href="/teams/{encodeURIComponent(h2h.team)}" class="h2h-row">
            <div class="h2h-team" style="--c:{teamColor}">
              <span class="h2h-team-dot"></span>
              <span class="h2h-team-name">{h2h.team.split(' ')[0]}</span>
            </div>
            <div class="h2h-battle">
              <span class="h2h-driver-a">{h2h.driver_a}</span>
              <div class="h2h-bar-wrap">
                <div class="h2h-bar-a" style="width:{(qualiA / qualiTotal * 100).toFixed(1)}%;background:{teamColor}"></div>
                <div class="h2h-bar-b" style="width:{(qualiB / qualiTotal * 100).toFixed(1)}%;background:{teamColor}88"></div>
              </div>
              <span class="h2h-driver-b">{h2h.driver_b}</span>
            </div>
            <div class="h2h-stats">
              <span class="h2h-label">Quali</span>
              <span class="h2h-val">{qualiA}–{qualiB}</span>
              <span class="h2h-label">Race</span>
              <span class="h2h-val">{raceA}–{raceB}</span>
              {#if h2h.avg_quali_gap_sec != null}
                <span class="h2h-label">Δ Quali</span>
                <span class="h2h-val">{h2h.avg_quali_gap_sec.toFixed(3)}s</span>
              {/if}
            </div>
          </a>
        {/each}
      </div>
    {/snippet}
  </ChartContainer>
</div>

<style>
  .page { max-width: 1280px; margin: 0 auto; padding: 32px 32px 64px; display: flex; flex-direction: column; gap: 24px; }
  .page-header { margin-bottom: 0; }
  .page-title { font-family: var(--font-display); font-size: 44px; font-weight: 900; letter-spacing: -0.03em; line-height: 1; }
  .page-sub { font-family: var(--font-body); font-size: 11px; font-weight: 600; color: var(--text-muted); text-transform: uppercase; letter-spacing: 0.08em; margin-top: 8px; }

  .constructor-grid {
    display: grid;
    grid-template-columns: repeat(5, 1fr);
    gap: 12px;
  }
  @media (max-width: 1100px) { .constructor-grid { grid-template-columns: repeat(3, 1fr); } }
  @media (max-width: 700px) { .constructor-grid { grid-template-columns: repeat(2, 1fr); } }

  .team-card {
    background: var(--bg-secondary);
    border: var(--card-border);
    border-radius: var(--card-radius);
    overflow: hidden;
    display: flex;
    align-items: stretch;
    transition: border-color var(--transition-fast), background var(--transition-fast);
  }
  .team-card:hover { border-color: var(--border-hover); background: var(--bg-tertiary); }

  .team-bar { width: 3px; flex-shrink: 0; }
  .team-info { padding: 14px 16px; display: flex; flex-direction: column; gap: 3px; flex: 1; }
  .team-pos { font-size: 11px; color: var(--text-muted); font-weight: 600; }
  .team-name { font-size: 13px; font-weight: 600; font-family: var(--font-display); color: var(--text-primary); }
  .team-pts { font-size: 18px; font-weight: 700; font-family: var(--font-display); color: var(--text-primary); letter-spacing: -0.03em; }

  .legend-row { display: flex; flex-wrap: wrap; gap: 4px 8px; padding-top: 12px; border-top: 1px solid var(--border); margin-top: 12px; }
  .legend-btn { display: flex; align-items: center; gap: 5px; font-size: 11px; color: var(--text-secondary); background: none; border: none; padding: 3px 6px; border-radius: 4px; cursor: pointer; transition: background var(--transition-fast), color var(--transition-fast); }
  .legend-btn:hover, .legend-btn.active { background: var(--bg-tertiary); color: var(--text-primary); }
  .dot { width: 7px; height: 7px; border-radius: 50%; flex-shrink: 0; }

  .no-data { color: var(--text-muted); font-size: 13px; padding: 24px 0; text-align: center; }

  .h2h-table { display: flex; flex-direction: column; gap: 0; }

  .h2h-row {
    display: grid;
    grid-template-columns: 110px 1fr 200px;
    align-items: center;
    gap: 20px;
    padding: 12px 0;
    border-bottom: 1px solid var(--grid-line);
    transition: background var(--transition-fast);
  }
  .h2h-row:last-child { border-bottom: none; }
  .h2h-row:hover { background: var(--bg-tertiary); margin: 0 -24px; padding: 12px 24px; }

  .h2h-team { display: flex; align-items: center; gap: 8px; }
  .h2h-team-dot { width: 10px; height: 10px; border-radius: 50%; background: var(--c); flex-shrink: 0; }
  .h2h-team-name { font-size: 13px; font-weight: 600; font-family: var(--font-display); }

  .h2h-battle { display: flex; align-items: center; gap: 10px; }
  .h2h-driver-a, .h2h-driver-b { font-size: 11.5px; font-weight: 600; font-family: var(--font-display); color: var(--text-secondary); width: 28px; flex-shrink: 0; }
  .h2h-driver-b { text-align: right; }
  .h2h-bar-wrap { flex: 1; height: 6px; background: var(--bg-tertiary); border-radius: 3px; overflow: hidden; display: flex; }
  .h2h-bar-a, .h2h-bar-b { height: 100%; transition: width 400ms cubic-bezier(.4,0,.2,1); }

  .h2h-stats { display: grid; grid-template-columns: 1fr 1fr; gap: 2px 12px; font-size: 11px; }
  .h2h-label { color: var(--text-muted); }
  .h2h-val { font-weight: 600; font-family: var(--font-display); color: var(--text-primary); font-variant-numeric: tabular-nums; }
</style>
