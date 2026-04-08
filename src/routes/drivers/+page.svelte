<script lang="ts">
  import { store, getDriverColor, getTeamColor, getRaceAbbr } from '$lib/data/index.svelte.js';
  import ChartContainer from '$lib/components/ui/ChartContainer.svelte';
  import BumpChart from '$lib/components/charts/BumpChart.svelte';
  import ScatterPlot from '$lib/components/charts/ScatterPlot.svelte';
  import BoxPlot from '$lib/components/charts/BoxPlot.svelte';
  import SectorHeatmap from '$lib/components/charts/SectorHeatmap.svelte';
  import { formatLapTime } from '$lib/utils/format.js';

  const DEFAULT_DRIVERS = ['NOR', 'VER', 'PIA', 'RUS', 'LEC', 'HAM'];
  const ALL_DRIVER_CODES = $derived(
    [...new Set(store.raceResults.map(r => r.driver))].sort()
  );

  let selectedDrivers = $state<string[]>(DEFAULT_DRIVERS);

  function toggleDriver(code: string) {
    if (selectedDrivers.includes(code)) {
      if (selectedDrivers.length > 1) selectedDrivers = selectedDrivers.filter(d => d !== code);
    } else {
      selectedDrivers = [...selectedDrivers, code];
    }
  }

  // Final championship standings for pill selector ordering
  const finalRound = $derived(Math.max(...store.championship.map(e => e.round)));
  const driverStandings = $derived(
    store.championship
      .filter(e => e.round === finalRound)
      .sort((a, b) => a.championship_position - b.championship_position)
  );

  const bumpSeries = $derived(
    selectedDrivers.map(code => {
      const pts = store.championship
        .filter(e => e.driver === code)
        .sort((a, b) => a.round - b.round)
        .map(e => ({ x: e.round, y: e.championship_position }));
      return { key: code, label: code, color: getDriverColor(code), points: pts };
    }).filter(s => s.points.length > 0)
  );

  const maxPosition = $derived(Math.max(...bumpSeries.flatMap(s => s.points.map(p => p.y)), 10));

  function roundLabel(r: number): string {
    const race = store.races.find(rc => rc.round === r);
    return race ? getRaceAbbr(race.name) : String(r);
  }

  const scatterDots = $derived(
    selectedDrivers.map(code => {
      const qualiEntries = store.qualifying.filter(q => q.driver === code && q.position != null);
      const raceEntries = store.raceResults.filter(r => r.driver === code && r.position != null);
      const avgQuali = qualiEntries.length
        ? qualiEntries.reduce((s, q) => s + (q.position ?? 0), 0) / qualiEntries.length : null;
      const avgRace = raceEntries.length
        ? raceEntries.reduce((s, r) => s + (r.position ?? 0), 0) / raceEntries.length : null;
      return avgQuali !== null && avgRace !== null
        ? { key: code, label: code, color: getDriverColor(code), x: avgQuali, y: avgRace, r: 5 } : null;
    }).filter(Boolean) as { key: string; label: string; color: string; x: number; y: number; r: number }[]
  );

  const boxData = $derived(
    selectedDrivers.map(code => {
      const s = store.lapSummary.find(ls => ls.driver === code && ls.compound === 'ALL');
      if (!s) return null;
      return { key: code, label: code, color: getDriverColor(code), min: s.min, q1: s.q1, median: s.median, q3: s.q3, max: s.max, mean: s.mean };
    }).filter(Boolean) as { key: string; label: string; color: string; min: number; q1: number; median: number; q3: number; max: number; mean: number }[]
  );

  // Sector heatmap — all rounds, all selected drivers
  const heatmapRounds = $derived(
    [...new Set(store.lapSummary.map(ls => ls.round))].sort((a, b) => a - b)
  );

  const roundLabels = $derived(
    Object.fromEntries(
      store.races.map(r => [r.round, getRaceAbbr(r.name)])
    ) as Record<number, string>
  );

  const driverColorMap = $derived(
    Object.fromEntries(selectedDrivers.map(d => [d, getDriverColor(d)])) as Record<string, string>
  );

</script>

<svelte:head><title>F1 2025 — Drivers</title></svelte:head>

<div class="page">
  <div class="page-header">
    <div class="header-left">
      <p class="issue-label">Driver Analysis</p>
      <h1 class="page-title">The Grid</h1>
    </div>
    <p class="header-note">Compare up to all drivers across championship rounds</p>
  </div>

  <!-- Compact driver selector -->
  <div class="driver-selector">
    {#each driverStandings as entry}
      {@const code = entry.driver}
      {@const color = getDriverColor(code)}
      {@const selected = selectedDrivers.includes(code)}
      <button
        class="driver-pill"
        class:selected
        style="--color:{color}"
        onclick={() => toggleDriver(code)}
        title="{entry.driver_name} · {entry.cumulative_points} pts"
      >
        <div class="pill-avatar">
          <img
            src="/assets/drivers/{code.toLowerCase()}.png"
            alt={code}
            class="pill-photo"
            onerror={(e) => { (e.currentTarget as HTMLImageElement).style.display='none'; }}
          />
        </div>
        <span class="pill-code">{code}</span>
      </button>
    {/each}
  </div>

  <!-- Championship position bump chart -->
  <ChartContainer
    title="Championship Position Over Time"
    subtitle="Position rank after each round — lower is better"
  >
    {#snippet children()}
      <BumpChart
        series={bumpSeries}
        maxPos={Math.min(maxPosition + 1, 20)}
        height={420}
        xFormat={roundLabel}
      />
    {/snippet}
  </ChartContainer>

  <div class="two-col">
    <ChartContainer
      title="Qualifying vs Race Position"
      subtitle="Avg. quali position vs avg. race finish"
    >
      {#snippet children()}
        <ScatterPlot
          dots={scatterDots}
          height={300}
          xLabel="Avg. qualifying position"
          yLabel="Avg. race finish position"
          xFormat={(v) => `P${v.toFixed(1)}`}
          yFormat={(v) => `P${v.toFixed(1)}`}
          xInvert
          yInvert
          refLine
        />
        <p class="chart-note">Below diagonal = gains positions from grid.</p>
      {/snippet}
    </ChartContainer>

    <ChartContainer
      title="Lap Time Distributions"
      subtitle="Race lap times across the season (excludes pit laps)"
    >
      {#snippet children()}
        <BoxPlot data={boxData} height={300} yLabel="Lap time" yFormat={formatLapTime} />
      {/snippet}
    </ChartContainer>
  </div>

  <!-- Sector heatmap -->
  <ChartContainer
    title="Pace Heatmap"
    subtitle="Mean lap time relative to fastest driver per circuit — green = fastest"
  >
    {#snippet children()}
      <SectorHeatmap
        lapSummary={store.lapSummary}
        drivers={selectedDrivers}
        rounds={heatmapRounds}
        roundLabels={roundLabels}
        driverColors={driverColorMap}
        height={280}
      />
    {/snippet}
  </ChartContainer>

  <ChartContainer title="Final Championship Standings" subtitle="After Round 24">
    {#snippet children()}
      <div class="standings-table">
        {#each store.championship.filter(e => e.round === Math.max(...store.championship.map(e => e.round))).sort((a, b) => a.championship_position - b.championship_position) as entry}
          <div class="standing-row" class:highlighted={selectedDrivers.includes(entry.driver)}>
            <span class="pos tabular">{entry.championship_position}</span>
            <span class="team-dot" style="background:{getTeamColor(entry.team)}"></span>
            <a href="/drivers/{entry.driver}" class="driver-link">{entry.driver_name}</a>
            <span class="team-name">{entry.team}</span>
            <span class="pts tabular">{entry.cumulative_points}</span>
          </div>
        {/each}
      </div>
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
    align-items: flex-end;
    justify-content: space-between;
    gap: 24px;
    flex-wrap: wrap;
    border-bottom: 1px solid var(--border);
    padding-bottom: 20px;
  }

  .header-left { border-left: 3px solid var(--accent); padding-left: 16px; }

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
    font-family: var(--font-display);
    font-size: clamp(52px, 6vw, 80px);
    font-weight: 900;
    letter-spacing: -0.04em;
    line-height: 0.92;
    color: var(--text-primary);
  }

  .header-note {
    font-family: var(--font-body);
    font-size: 11px;
    color: var(--text-muted);
    text-align: right;
    max-width: 200px;
  }

  /* ── Compact driver selector ────────────────────────────────────── */
  .driver-selector {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    padding: 14px 0;
    border-top: 1px solid var(--border);
    border-bottom: 1px solid var(--border);
  }

  .driver-pill {
    display: flex;
    align-items: center;
    gap: 6px;
    background: none;
    border: 1px solid var(--border);
    cursor: pointer;
    padding: 4px 10px 4px 4px;
    transition: border-color var(--transition-fast), background var(--transition-fast), opacity var(--transition-fast), transform 0.15s cubic-bezier(0.25, 1, 0.5, 1);
    opacity: 0.5;
  }

  .driver-pill:hover { opacity: 0.8; background: var(--bg-secondary); transform: translateY(-2px); }
  .driver-pill:active { transform: translateY(0); }
  .driver-pill.selected { opacity: 1; border-color: var(--color); background: var(--bg-secondary); }

  .pill-avatar {
    width: 28px;
    height: 28px;
    overflow: hidden;
    background: var(--bg-tertiary);
    flex-shrink: 0;
  }

  .pill-photo {
    width: 100%;
    height: 100%;
    object-fit: cover;
    object-position: top center;
    display: block;
  }

  .pill-code {
    font-family: var(--font-display);
    font-size: 11px;
    font-weight: 700;
    color: var(--text-primary);
    letter-spacing: 0.06em;
  }

  .driver-pill.selected .pill-code { color: var(--color); }

  /* ── Charts ─────────────────────────────────────────────────────── */
  .two-col { display: grid; grid-template-columns: 1fr 1fr; gap: 40px; }

  .chart-note { font-size: 11px; color: var(--text-muted); margin-top: 8px; font-style: italic; }

  .standings-table { display: flex; flex-direction: column; }

  .standing-row {
    display: grid;
    grid-template-columns: 28px 10px 1fr 1fr 60px;
    align-items: center;
    gap: 12px;
    padding: 10px 0;
    border-bottom: 1px solid var(--border);
    transition: background var(--transition-fast);
  }

  .standing-row:last-child { border-bottom: none; }
  .standing-row.highlighted { background: var(--bg-secondary); margin: 0 -4px; padding: 10px 4px; }

  .pos { font-size: 12px; font-weight: 600; color: var(--text-muted); text-align: right; }
  .team-dot { width: 10px; height: 10px; border-radius: 50%; flex-shrink: 0; }
  .driver-link { font-size: 13px; font-weight: 500; color: var(--text-primary); transition: color var(--transition-fast); }
  .driver-link:hover { color: var(--accent); }
  .team-name { font-size: 12px; color: var(--text-muted); }
  .pts { font-size: 13px; font-weight: 600; color: var(--text-primary); text-align: right; font-family: var(--font-display); }

  @media (max-width: 900px) {
    .page { padding: 24px 20px 60px; gap: 32px; }
    .two-col { grid-template-columns: 1fr; gap: 32px; }
  }
</style>
