<script lang="ts">
  import { page } from '$app/stores';
  import { store, getTeamColor, getDriverColor, loadOnDemand, loadRacePositions, loadLapTimes } from '$lib/data/index.svelte.js';
  import { onMount } from 'svelte';
  import ChartContainer from '$lib/components/ui/ChartContainer.svelte';
  import Select from '$lib/components/ui/Select.svelte';
  import BarChart from '$lib/components/charts/BarChart.svelte';
  import SlopeChart from '$lib/components/charts/SlopeChart.svelte';
  import StintChart from '$lib/components/charts/StintChart.svelte';
  import CircuitMap from '$lib/components/charts/CircuitMap.svelte';
  import RacePositionChart from '$lib/components/charts/RacePositionChart.svelte';
  import QualifyingKnockout from '$lib/components/charts/QualifyingKnockout.svelte';
  import TyreDegradation from '$lib/components/charts/TyreDegradation.svelte';
  import { formatGap } from '$lib/utils/format.js';
  import type { RacePosition } from '$lib/data/index.svelte.js';

  onMount(() => {
    loadOnDemand();
    loadRacePositions();
    loadLapTimes();
  });

  const initialRound = parseInt($page.url.searchParams.get('round') ?? '24');
  let selectedRound = $state(isNaN(initialRound) ? 24 : initialRound);

  const raceOptions = $derived(
    store.races.map(r => ({ value: r.round, label: `Rnd ${r.round} — ${r.name}` }))
  );

  const currentRace = $derived(store.races.find(r => r.round === selectedRound));

  const raceResults = $derived(
    store.raceResults
      .filter(r => r.round === selectedRound)
      .sort((a, b) => (a.position ?? 99) - (b.position ?? 99))
  );

  const winner = $derived(raceResults.find(r => r.position === 1));

  const podium = $derived(
    raceResults.filter(r => r.position != null && r.position <= 3)
  );

  const gapBars = $derived(
    raceResults.map(r => ({
      key: r.driver,
      label: r.driver,
      value: r.position === 1 ? 0 : (r.race_time_sec ?? 0),
      color: getTeamColor(r.team),
      subLabel: r.position === 1 ? 'WINNER' : r.status,
    }))
  );

  const maxGap = $derived(Math.max(1, ...gapBars.filter(b => b.value > 0).map(b => b.value)));

  const slopePairs = $derived(
    raceResults
      .filter(r => r.grid != null && r.position != null)
      .map(r => ({
        key: r.driver,
        label: r.driver,
        color: getTeamColor(r.team),
        from: r.grid!,
        to: r.position!,
      }))
      .sort((a, b) => a.from - b.from)
  );

const pitStopsRace = $derived(store.pitStops.filter(p => p.round === selectedRound));

  const stints = $derived.by(() => {
    const driverOrder = raceResults.map(r => r.driver);
    const totalLaps = currentRace?.total_laps ?? 60;
    const result: { driver: string; team: string; startLap: number; endLap: number; compound: string; color: string }[] = [];
    for (const drv of driverOrder) {
      const team = raceResults.find(r => r.driver === drv)?.team ?? '';
      const stops = pitStopsRace.filter(p => p.driver === drv).sort((a, b) => (a.lap ?? 0) - (b.lap ?? 0));
      if (stops.length === 0) {
        const compound = store.lapSummary.find(ls => ls.round === selectedRound && ls.driver === drv && ls.compound !== 'ALL')?.compound ?? 'UNKNOWN';
        result.push({ driver: drv, team, startLap: 0, endLap: totalLaps, compound, color: getTeamColor(team) });
      } else {
        let start = 0;
        for (const stop of stops) {
          result.push({ driver: drv, team, startLap: start, endLap: stop.lap ?? totalLaps, compound: stop.compound_from ?? 'UNKNOWN', color: getTeamColor(team) });
          start = stop.lap ?? totalLaps;
        }
        const last = stops[stops.length - 1];
        result.push({ driver: drv, team, startLap: last.lap ?? 0, endLap: totalLaps, compound: last.compound_to ?? 'UNKNOWN', color: getTeamColor(team) });
      }
    }
    return result;
  });

  // Race position timeline — one series per driver for the selected round
  const racePositionSeries = $derived.by(() => {
    if (!store.racePositionsReady) return [];
    const byDriver = new Map<string, { x: number; y: number }[]>();
    for (const pos of store.racePositions) {
      if (pos.round !== selectedRound || pos.position == null) continue;
      if (!byDriver.has(pos.driver)) byDriver.set(pos.driver, []);
      byDriver.get(pos.driver)!.push({ x: pos.lap_number, y: pos.position });
    }
    return Array.from(byDriver.entries()).map(([driver, points]) => {
      const team = raceResults.find(r => r.driver === driver)?.team ?? '';
      return {
        key: driver,
        label: driver,
        color: getTeamColor(team),
        points: points.sort((a, b) => a.x - b.x),
      };
    });
  });

  // Qualifying data for the selected round
  const qualifyingForRound = $derived(
    store.qualifying.filter(q => q.round === selectedRound)
  );

  const driverColorMap = $derived(
    Object.fromEntries(store.drivers.map(d => [d.code, getDriverColor(d.code)]))
  );

  const driverNameMap = $derived(
    Object.fromEntries(store.drivers.map(d => [d.code, d.full_name]))
  );

  function podiumGap(r: typeof raceResults[number]): string {
    if (r.position === 1) return 'WINNER';
    if (r.status && r.status !== 'Finished') return r.status;
    return formatGap(r.race_time_sec);
  }
</script>

<svelte:head><title>F1 2025 — {currentRace?.name ?? 'Races'}</title></svelte:head>

<div class="page">
  <div class="page-header">
    <div class="header-left">
      <p class="issue-label">Race Analysis</p>
      <h1 class="page-title">{currentRace?.name ?? 'Select a race'}</h1>
    </div>
    <Select options={raceOptions} bind:value={selectedRound} label="Race" />
  </div>

  <!-- Race hero: portrait-led, circuit as secondary decoration -->
  {#if currentRace}
    <div class="race-hero">

      <!-- Left: podium with large driver portraits -->
      <div class="hero-podium">
        <p class="section-label">Result</p>

        {#if podium.length > 0}
          <!-- P1: dominant portrait -->
          {#each podium as r}
            <div class="podium-row" class:p1={r.position === 1} class:p2={r.position === 2} class:p3={r.position === 3}>
              {#if r.position === 1}
                <!-- Winner: large portrait + name -->
                <div class="winner-block">
                  <img
                    src="/assets/drivers/{r.driver.toLowerCase()}.png"
                    alt={r.driver}
                    class="winner-portrait"
                    onerror={(e) => { (e.currentTarget as HTMLImageElement).style.display='none'; }}
                  />
                  <div class="winner-info">
                    <span class="winner-pos">01</span>
                    <span class="winner-code" style="color:{getTeamColor(r.team)}">{r.driver}</span>
                    <span class="winner-team">{r.team}</span>
                    <span class="winner-gap">WINNER</span>
                  </div>
                </div>
              {:else}
                <!-- P2/P3: medium portrait + compact info -->
                <div class="runner-block">
                  <img
                    src="/assets/drivers/{r.driver.toLowerCase()}.png"
                    alt={r.driver}
                    class="runner-portrait"
                    onerror={(e) => { (e.currentTarget as HTMLImageElement).style.display='none'; }}
                  />
                  <div class="runner-info">
                    <span class="runner-pos">0{r.position}</span>
                    <div>
                      <span class="runner-code" style="color:{getTeamColor(r.team)}">{r.driver}</span>
                      <span class="runner-team">{r.team}</span>
                    </div>
                    <span class="runner-gap">{podiumGap(r)}</span>
                  </div>
                </div>
              {/if}
            </div>
          {/each}
        {:else}
          <p class="no-data">Results unavailable</p>
        {/if}
      </div>

      <!-- Right: race metadata + small circuit decoration -->
      <div class="hero-meta">
        <div class="meta-top">
          <div class="meta-row">
            <span class="meta-label">Round</span>
            <span class="meta-val">{currentRace.round}</span>
          </div>
          <div class="meta-row">
            <span class="meta-label">Circuit</span>
            <span class="meta-val">{currentRace.circuit}</span>
          </div>
          <div class="meta-row">
            <span class="meta-label">Country</span>
            <span class="meta-val">{currentRace.country}</span>
          </div>
          <div class="meta-row">
            <span class="meta-label">Date</span>
            <span class="meta-val">{currentRace.date}</span>
          </div>
          {#if currentRace.total_laps}
            <div class="meta-row">
              <span class="meta-label">Laps</span>
              <span class="meta-val">{currentRace.total_laps}</span>
            </div>
          {/if}
          {#if currentRace.is_sprint_weekend}
            <div class="meta-row">
              <span class="meta-label">Format</span>
              <span class="meta-val" style="color:var(--positive)">Sprint Weekend</span>
            </div>
          {/if}
          {#if currentRace.weather}
            <div class="meta-row">
              <span class="meta-label">Air temp</span>
              <span class="meta-val">{currentRace.weather.air_temp_c?.toFixed(1)}°C</span>
            </div>
            <div class="meta-row">
              <span class="meta-label">Track temp</span>
              <span class="meta-val">{currentRace.weather.track_temp_c?.toFixed(1)}°C</span>
            </div>
            <div class="meta-row">
              <span class="meta-label">Humidity</span>
              <span class="meta-val">{currentRace.weather.humidity_pct?.toFixed(0)}%</span>
            </div>
          {/if}
        </div>

        <!-- Small circuit decoration -->
        <div class="circuit-decoration">
          <p class="circuit-label">Circuit layout</p>
          <CircuitMap
            round={selectedRound}
            height={160}
            accentColor={winner ? getTeamColor(winner.team) : undefined}
          />
        </div>
      </div>
    </div>
  {/if}

  <!-- Qualifying knockout -->
  {#if qualifyingForRound.length > 0}
    <ChartContainer title="Qualifying" subtitle="Q1 / Q2 / Q3 times — faded dots eliminated, dashed line = cutoff">
      {#snippet children()}
        <QualifyingKnockout
          qualifying={qualifyingForRound}
          colors={driverColorMap}
          driverNames={driverNameMap}
          height={420}
        />
      {/snippet}
    </ChartContainer>
  {/if}

  <!-- Race position timeline -->
  <ChartContainer title="Race Position Timeline" subtitle="Lap-by-lap positions for all drivers">
    {#snippet children()}
      {#if store.racePositionsLoading}
        <div class="no-data">Loading race positions…</div>
      {:else if racePositionSeries.length > 0}
        <RacePositionChart
          series={racePositionSeries}
          totalLaps={currentRace?.total_laps ?? 60}
          height={400}
        />
      {:else}
        <div class="no-data">Race position data unavailable for this round.</div>
      {/if}
    {/snippet}
  </ChartContainer>

  <!-- Analysis charts -->
  <ChartContainer
    title="Race Result — Gap to Winner"
    subtitle="Bar length = time gap to winner"
  >
    {#snippet children()}
      <BarChart
        bars={gapBars}
        height={Math.max(300, raceResults.length * 22 + 60)}
        horizontal
        yFormat={(v) => v === 0 ? '—' : `+${v.toFixed(1)}s`}
        maxVal={maxGap * 1.1}
      />
    {/snippet}
  </ChartContainer>

  <ChartContainer title="Grid → Finish Positions" subtitle="Lines show position changes during the race">
    {#snippet children()}
      <SlopeChart pairs={slopePairs} height={Math.max(340, slopePairs.length * 16 + 60)} />
    {/snippet}
  </ChartContainer>

  <ChartContainer title="Tyre Strategy" subtitle="Stint visualization — compound color, width = laps">
    {#snippet children()}
      {#if store.pitStops.length > 0}
        <StintChart
          stints={stints}
          drivers={raceResults.map(r => r.driver)}
          totalLaps={currentRace?.total_laps ?? 60}
          height={Math.max(280, raceResults.length * 22 + 60)}
        />
      {:else}
        <div class="no-data">Loading pit stop data…</div>
      {/if}
    {/snippet}
  </ChartContainer>

  <ChartContainer title="Tyre Degradation" subtitle="Lap time vs tyre age for this race — dots = individual laps, lines = degradation trend">
    {#snippet children()}
      {#if store.lapTimesLoading}
        <div class="no-data">Loading lap times…</div>
      {:else if store.lapTimesReady}
        <TyreDegradation
          laps={store.lapTimes}
          drivers={raceResults.map(r => r.driver)}
          driverColors={driverColorMap}
          round={selectedRound}
          height={360}
        />
      {:else}
        <div class="no-data">Lap time data unavailable.</div>
      {/if}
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

  .page-header {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 24px;
    flex-wrap: wrap;
  }

  .header-left {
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
    margin-bottom: 6px;
  }

  .page-title {
    font-family: var(--font-editorial);
    font-size: clamp(28px, 3.5vw, 48px);
    font-weight: 700;
    letter-spacing: -0.02em;
    line-height: 1.1;
    color: var(--text-primary);
  }

  /* ── Race hero ─────────────────────────────────────────────────── */
  .race-hero {
    display: grid;
    grid-template-columns: 1fr 280px;
    gap: 0;
    border-top: 2px solid var(--text-primary);
    border-bottom: 1px solid var(--border);
  }

  /* Left: podium with large portraits */
  .hero-podium {
    padding: 24px 32px 24px 0;
    border-right: 1px solid var(--border);
    display: flex;
    flex-direction: column;
    gap: 0;
  }

  .section-label {
    font-family: var(--font-body);
    font-size: 9px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.14em;
    color: var(--text-muted);
    margin-bottom: 16px;
  }

  /* Winner block */
  .winner-block {
    display: flex;
    align-items: flex-end;
    gap: 20px;
    padding-bottom: 20px;
    border-bottom: 1px solid var(--border);
    margin-bottom: 16px;
  }

  .winner-portrait {
    width: 180px;
    height: 180px;
    object-fit: cover;
    object-position: top center;
    flex-shrink: 0;
    background: var(--bg-secondary);
  }

  .winner-info {
    display: flex;
    flex-direction: column;
    gap: 4px;
    padding-bottom: 8px;
  }

  .winner-pos {
    font-family: var(--font-display);
    font-size: 11px;
    font-weight: 700;
    color: var(--text-muted);
    letter-spacing: 0.1em;
  }

  .winner-code {
    font-family: var(--font-display);
    font-size: 56px;
    font-weight: 900;
    letter-spacing: -0.02em;
    line-height: 1;
  }

  .winner-team {
    font-family: var(--font-body);
    font-size: 12px;
    color: var(--text-muted);
    font-weight: 500;
  }

  .winner-gap {
    font-family: var(--font-body);
    font-size: 9px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.14em;
    color: var(--accent);
    margin-top: 4px;
  }

  /* Runner blocks (P2/P3) */
  .runner-block {
    display: flex;
    align-items: center;
    gap: 16px;
    padding: 10px 0;
    border-bottom: 1px solid rgba(28,25,23,0.05);
  }

  .runner-block:last-child { border-bottom: none; }

  .runner-portrait {
    width: 72px;
    height: 72px;
    object-fit: cover;
    object-position: top center;
    flex-shrink: 0;
    background: var(--bg-secondary);
  }

  .runner-info {
    display: flex;
    align-items: center;
    gap: 14px;
    flex: 1;
  }

  .runner-pos {
    font-family: var(--font-display);
    font-size: 22px;
    font-weight: 900;
    color: var(--text-muted);
    letter-spacing: -0.01em;
    min-width: 28px;
  }

  .runner-code {
    display: block;
    font-family: var(--font-display);
    font-size: 22px;
    font-weight: 700;
    letter-spacing: 0.02em;
    line-height: 1;
  }

  .runner-team {
    display: block;
    font-family: var(--font-body);
    font-size: 10px;
    color: var(--text-muted);
    margin-top: 2px;
  }

  .runner-gap {
    margin-left: auto;
    font-family: var(--font-body);
    font-size: 11px;
    font-weight: 600;
    color: var(--text-muted);
    white-space: nowrap;
  }

  /* Right: race metadata */
  .hero-meta {
    padding: 24px 0 24px 28px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: 20px;
  }

  .meta-top { display: flex; flex-direction: column; gap: 0; }

  .meta-row {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    gap: 12px;
    padding: 7px 0;
    border-bottom: 1px solid rgba(28,25,23,0.05);
  }

  .meta-row:first-child { border-top: 1px solid rgba(28,25,23,0.05); }

  .meta-label {
    font-family: var(--font-body);
    font-size: 9px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.12em;
    color: var(--text-muted);
    white-space: nowrap;
  }

  .meta-val {
    font-family: var(--font-body);
    font-size: 11px;
    font-weight: 600;
    color: var(--text-secondary);
    text-align: right;
  }

  /* Circuit decoration */
  .circuit-decoration {
    border-top: 1px solid var(--border);
    padding-top: 16px;
  }

  .circuit-label {
    font-family: var(--font-body);
    font-size: 9px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.12em;
    color: var(--text-muted);
    margin-bottom: 8px;
  }

  @media (max-width: 900px) {
    .page { padding: 24px 20px 60px; }
    .race-hero { grid-template-columns: 1fr; }
    .hero-podium { border-right: none; padding-right: 0; border-bottom: 1px solid var(--border); padding-bottom: 24px; }
    .hero-meta { padding-left: 0; padding-top: 20px; }
    .winner-portrait { width: 120px; height: 120px; }
    .winner-code { font-size: 40px; }
  }

  .no-data {
    color: var(--text-muted);
    font-size: 13px;
    padding: 24px 0;
    text-align: center;
  }
</style>
