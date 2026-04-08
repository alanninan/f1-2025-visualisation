<script lang="ts">
  import { store, getTeamColor, getDriverColor, getRaceAbbr, loadOnDemand } from '$lib/data/index.svelte.js';
  import { onMount } from 'svelte';
  import ChartContainer from '$lib/components/ui/ChartContainer.svelte';
  import LineChart from '$lib/components/charts/LineChart.svelte';
  import DotMatrix from '$lib/components/charts/DotMatrix.svelte';

  onMount(() => { loadOnDemand(); });

  const finalRound = $derived(Math.max(...store.championship.map(e => e.round)));

  const finalStandings = $derived(
    store.championship
      .filter(e => e.round === finalRound)
      .sort((a, b) => a.championship_position - b.championship_position)
  );

  const champion = $derived(finalStandings[0]);
  const championTeam = $derived(champion?.team ?? '');
  const championPts = $derived(champion?.cumulative_points ?? 0);

  const finalConstructors = $derived(
    store.constructors
      .filter(e => e.round === finalRound)
      .sort((a, b) => a.championship_position - b.championship_position)
  );
  const wcc = $derived(finalConstructors[0]);

  const wins = $derived(
    store.raceResults.filter(r => r.position === 1).reduce<Record<string, number>>((acc, r) => {
      acc[r.driver] = (acc[r.driver] ?? 0) + 1;
      return acc;
    }, {})
  );
  const topWinner = $derived(
    Object.entries(wins).sort(([, a], [, b]) => b - a)[0]
  );

  // Most poles (qualifying position = 1)
  const poles = $derived(
    store.qualifying.filter(q => q.position === 1).reduce<Record<string, number>>((acc, q) => {
      acc[q.driver] = (acc[q.driver] ?? 0) + 1;
      return acc;
    }, {})
  );
  const topPoleman = $derived(Object.entries(poles).sort(([, a], [, b]) => b - a)[0]);

  // Most fastest laps (driver with min fastest_lap_sec per round)
  const fastestLaps = $derived.by(() => {
    const counts: Record<string, number> = {};
    const rounds = [...new Set(store.raceResults.map(r => r.round))];
    for (const round of rounds) {
      const roundResults = store.raceResults.filter(r => r.round === round && r.fastest_lap_sec != null);
      if (roundResults.length === 0) continue;
      const fastest = roundResults.reduce((best, r) => (r.fastest_lap_sec! < best.fastest_lap_sec!) ? r : best);
      counts[fastest.driver] = (counts[fastest.driver] ?? 0) + 1;
    }
    return counts;
  });
  const topFastestLap = $derived(Object.entries(fastestLaps).sort(([, a], [, b]) => b - a)[0]);

  // Top 6 drivers from standings for championship series
  const top6Drivers = $derived(finalStandings.slice(0, 6).map(e => e.driver));

  const champSeries = $derived(
    top6Drivers.map(code => {
      const pts = store.championship
        .filter(e => e.driver === code)
        .sort((a, b) => a.round - b.round)
        .map(e => ({ x: e.round, y: e.cumulative_points }));
      return { key: code, label: code, color: getDriverColor(code), points: pts };
    }).filter(s => s.points.length > 0)
  );

  // Championship gap: P1 points − P2 points per round
  const gapSeries = $derived.by(() => {
    const rounds = [...new Set(store.championship.map(e => e.round))].sort((a, b) => a - b);
    const p1Code = champion?.driver;
    const p2Code = finalStandings[1]?.driver;
    if (!p1Code || !p2Code) return [];
    const pts: { x: number; y: number }[] = [];
    for (const round of rounds) {
      const p1 = store.championship.find(e => e.driver === p1Code && e.round === round)?.cumulative_points ?? 0;
      const p2 = store.championship.find(e => e.driver === p2Code && e.round === round)?.cumulative_points ?? 0;
      pts.push({ x: round, y: p1 - p2 });
    }
    return [{ key: 'gap', label: `${p1Code} vs ${p2Code}`, color: getDriverColor(p1Code), points: pts }];
  });

  const raceWinners = $derived.by(() => {
    const raceWins = store.raceResults
      .filter(r => r.position === 1)
      .map(r => ({
        round: r.round,
        driver: r.driver,
        team: r.team,
        color: getTeamColor(r.team),
        isSprint: false,
        raceName: store.races.find(race => race.round === r.round)?.name ?? '',
      }));
    const sprintWins = store.sprint
      .filter(s => s.sprint_position === 1)
      .map(s => ({
        round: s.round,
        driver: s.driver,
        team: s.team,
        color: getTeamColor(s.team),
        isSprint: true,
        raceName: store.races.find(race => race.round === s.round)?.name ?? '',
      }));
    return [...raceWins, ...sprintWins];
  });

  const winnerDrivers = $derived(
    [...new Set(raceWinners.map(w => w.driver))].sort()
  );

  function roundLabel(r: number): string {
    const race = store.races.find(rc => rc.round === r);
    return race ? getRaceAbbr(race.name) : String(r);
  }
</script>

<svelte:head><title>F1 2025 — Overview</title></svelte:head>

<div class="page">
  <!-- Page header -->
  <div class="page-header">
    <p class="issue-label">2025 Formula One World Championship</p>
    <h1 class="page-title">Season<br>Overview</h1>
  </div>

  <!-- Editorial KPI strip — open stats, no boxes -->
  <div class="kpi-strip">
    <div class="kpi-item">
      <p class="kpi-label">World Champion</p>
      <p class="kpi-value" style={`color:${getTeamColor(championTeam)}`}>{champion?.driver_name?.split(' ').pop() ?? '—'}</p>
      <p class="kpi-sub">{championPts} pts · {championTeam}</p>
    </div>
    <div class="kpi-divider"></div>
    <div class="kpi-item">
      <p class="kpi-label">Constructors' Champion</p>
      <p class="kpi-value" style={`color:${getTeamColor(wcc?.team ?? '')}`}>{wcc?.team?.split(' ')[0] ?? '—'}</p>
      <p class="kpi-sub">{wcc?.cumulative_points} pts · 2025 WCC</p>
    </div>
    <div class="kpi-divider"></div>
    <div class="kpi-item">
      <p class="kpi-label">Most Race Wins</p>
      <p class="kpi-value" style={topWinner ? `color:${getDriverColor(topWinner[0])}` : ''}>
        {topWinner ? (store.drivers.find(d => d.code === topWinner[0])?.full_name?.split(' ').pop() ?? topWinner[0]) : '—'}
      </p>
      <p class="kpi-sub">{topWinner ? `${topWinner[1]} victories` : ''}</p>
    </div>
    <div class="kpi-divider"></div>
    <div class="kpi-item">
      <p class="kpi-label">Most Poles</p>
      <p class="kpi-value" style={topPoleman ? `color:${getDriverColor(topPoleman[0])}` : ''}>
        {topPoleman ? (store.drivers.find(d => d.code === topPoleman[0])?.full_name?.split(' ').pop() ?? topPoleman[0]) : '—'}
      </p>
      <p class="kpi-sub">{topPoleman ? `${topPoleman[1]} pole positions` : ''}</p>
    </div>
    <div class="kpi-divider"></div>
    <div class="kpi-item">
      <p class="kpi-label">Most Fastest Laps</p>
      <p class="kpi-value" style={topFastestLap ? `color:${getDriverColor(topFastestLap[0])}` : ''}>
        {topFastestLap ? (store.drivers.find(d => d.code === topFastestLap[0])?.full_name?.split(' ').pop() ?? topFastestLap[0]) : '—'}
      </p>
      <p class="kpi-sub">{topFastestLap ? `${topFastestLap[1]} fastest laps` : ''}</p>
    </div>
  </div>

  <!-- Championship gap: P1 lead over P2 -->
  {#if gapSeries.length > 0 && gapSeries[0].points.length > 0}
    <ChartContainer
      title="Championship Gap"
      subtitle="Points lead of P1 over P2 — the gap that defines the title fight"
    >
      {#snippet children()}
        <LineChart
          series={gapSeries}
          height={200}
          yLabel="Points lead"
          xLabel="Round"
          xFormat={roundLabel}
          animated
        />
        <div class="legend-row">
          <div class="legend-item">
            <span class="dot" style="background:{gapSeries[0].color}"></span>
            {gapSeries[0].label} points lead
          </div>
        </div>
      {/snippet}
    </ChartContainer>
  {/if}

  <!-- Championship battle -->
  <ChartContainer
    title="Championship Battle"
    subtitle="Cumulative points — top 6 drivers"
  >
    {#snippet children()}
      <LineChart
        series={champSeries}
        height={320}
        yLabel="Points"
        xLabel="Round"
        xFormat={roundLabel}
        animated
      />
      <div class="legend-row">
        {#each champSeries as s}
          <div class="legend-item">
            <span class="dot" style="background:{s.color}"></span>
            {s.label}
          </div>
        {/each}
      </div>
    {/snippet}
  </ChartContainer>

  <!-- Winners matrix -->
  <ChartContainer
    title="Race Winners"
    subtitle="Filled = race win · Hollow = sprint win"
  >
    {#snippet children()}
      <DotMatrix
        cells={raceWinners}
        races={store.races}
        drivers={winnerDrivers}
        height={winnerDrivers.length * 36 + 72}
      />
    {/snippet}
  </ChartContainer>
</div>

<style>
  .page {
    max-width: 1280px;
    margin: 0 auto;
    padding: 40px 40px 80px;
    display: flex;
    flex-direction: column;
    gap: 40px;
  }

  /* Editorial page header */
  .page-header {
    border-left: 3px solid var(--accent);
    padding-left: 16px;
  }

  .issue-label {
    font-family: var(--font-body);
    font-size: 9px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.16em;
    color: var(--accent);
    margin-bottom: 8px;
  }

  .page-title {
    font-family: var(--font-display);
    font-size: clamp(52px, 6vw, 80px);
    font-weight: 900;
    letter-spacing: -0.04em;
    line-height: 0.92;
    color: var(--text-primary);
  }

  /* KPI strip — horizontal editorial stats row */
  .kpi-strip {
    display: flex;
    align-items: stretch;
    gap: 0;
    border-top: 2px solid var(--text-primary);
    border-bottom: 1px solid var(--border);
    padding: 20px 0;
  }

  .kpi-item {
    flex: 1;
    padding: 0 24px;
  }

  .kpi-item:first-child { padding-left: 0; }
  .kpi-item:last-child  { padding-right: 0; }

  .kpi-divider {
    width: 1px;
    background: var(--border);
    flex-shrink: 0;
  }

  .kpi-label {
    font-family: var(--font-body);
    font-size: 9px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.14em;
    color: var(--text-muted);
    margin-bottom: 8px;
  }

  .kpi-value {
    font-family: var(--font-display);
    font-size: 40px;
    font-weight: 900;
    letter-spacing: -0.02em;
    line-height: 1;
    color: var(--text-primary);
  }

  .kpi-sub {
    font-family: var(--font-body);
    font-size: 11px;
    color: var(--text-muted);
    margin-top: 6px;
  }

  /* Legends */
  .legend-row {
    display: flex;
    flex-wrap: wrap;
    gap: 4px 12px;
    padding-top: 14px;
    border-top: 1px solid var(--border);
    margin-top: 12px;
  }

  .legend-item {
    display: flex;
    align-items: center;
    gap: 5px;
    font-size: 11.5px;
    color: var(--text-secondary);
  }

  .dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    flex-shrink: 0;
  }

  @media (max-width: 900px) {
    .page { padding: 24px 20px 60px; }
    .kpi-strip { flex-wrap: wrap; gap: 16px; border-bottom: none; }
    .kpi-divider { display: none; }
    .kpi-item { flex: 1 1 45%; padding: 0 0 16px; border-bottom: 1px solid var(--border); }
  }
</style>
