<script lang="ts">
  import { page } from '$app/stores';
  import { store, getTeamColor, getRaceAbbr, loadOnDemand } from '$lib/data/index.svelte.js';
  import { onMount } from 'svelte';
  import ChartContainer from '$lib/components/ui/ChartContainer.svelte';
  import LineChart from '$lib/components/charts/LineChart.svelte';
  import ScatterPlot from '$lib/components/charts/ScatterPlot.svelte';
  import SectorHeatmap from '$lib/components/charts/SectorHeatmap.svelte';
  import { countUp } from '$lib/utils/countUp.js';

  onMount(() => { loadOnDemand(); });

  const code = $derived(($page.params.code ?? '').toUpperCase());
  const driver = $derived(store.drivers.find(d => d.code === code));
  const teamColor = $derived(getTeamColor(driver?.team ?? ''));

  const raceEntries = $derived(store.raceResults.filter(r => r.driver === code).sort((a, b) => a.round - b.round));
  const champEntries = $derived(store.championship.filter(e => e.driver === code).sort((a, b) => a.round - b.round));

  const totalPts = $derived(champEntries[champEntries.length - 1]?.cumulative_points ?? 0);
  const wins = $derived(raceEntries.filter(r => r.position === 1).length);
  const podiums = $derived(raceEntries.filter(r => r.position != null && (r.position ?? 99) <= 3).length);
  const bestQuali = $derived(
    Math.min(...store.qualifying.filter(q => q.driver === code && q.position != null).map(q => q.position ?? 99))
  );

  const champPos = $derived(champEntries[champEntries.length - 1]?.championship_position ?? null);

  function roundLabel(r: number): string {
    const race = store.races.find(rc => rc.round === r);
    return race ? getRaceAbbr(race.name) : String(r);
  }

  const ptsSeries = $derived([{
    key: code,
    label: code,
    color: teamColor,
    points: champEntries.map(e => ({ x: e.round, y: e.cumulative_points })),
  }]);

  const positionDots = $derived(
    raceEntries.map(r => {
      const q = store.qualifying.find(q => q.driver === code && q.round === r.round);
      if (!q?.position || !r.position) return null;
      const race = store.races.find(rc => rc.round === r.round);
      return { key: `${r.round}`, label: getRaceAbbr(race?.name ?? ''), color: teamColor, x: q.position, y: r.position, r: 1 };
    }).filter(Boolean) as { key: string; label: string; color: string; x: number; y: number; r: number }[]
  );

  const COMPOUND_COLORS: Record<string, string> = {
    SOFT: '#e8002d', MEDIUM: '#ffd700', HARD: '#c8c8c8', INTERMEDIATE: '#39b54a', WET: '#0067ff',
  };

  // Tyre strategy per round
  const tyreStrategy = $derived(
    store.races.map(race => {
      const stops = store.pitStops.filter(p => p.driver === code && p.round === race.round)
        .sort((a, b) => (a.lap ?? 0) - (b.lap ?? 0));
      if (stops.length === 0) {
        const c = store.lapSummary.find(ls => ls.driver === code && ls.round === race.round && ls.compound !== 'ALL')?.compound;
        return { round: race.round, label: getRaceAbbr(race.name), compounds: c ? [c] : [] };
      }
      const compounds = [stops[0].compound_from, ...stops.map(s => s.compound_to)].filter(Boolean) as string[];
      return { round: race.round, label: getRaceAbbr(race.name), compounds };
    }).filter(r => r.compounds.length > 0)
  );

  // Sector heatmap data
  const heatmapRounds = $derived([...new Set(store.lapSummary.map(ls => ls.round))].sort((a, b) => a - b));
  const roundLabels = $derived(Object.fromEntries(store.races.map(r => [r.round, getRaceAbbr(r.name)])) as Record<number, string>);
  const driverColorMap = $derived({ [code]: teamColor });

  const finishDots = $derived(
    raceEntries.map(r => ({
      key: `${r.round}`,
      label: getRaceAbbr(store.races.find(rc => rc.round === r.round)?.name ?? ''),
      color: r.position == null ? 'var(--negative)' : (r.position ?? 99) <= 3
        ? (r.position === 1 ? 'var(--gold)' : r.position === 2 ? 'var(--silver)' : 'var(--bronze)')
        : teamColor,
      x: r.round,
      y: r.position ?? 21,
      r: 1,
    }))
  );
</script>

<svelte:head>
  <title>F1 2025 — {driver?.full_name ?? code}</title>
</svelte:head>

<div class="page">
  {#if !driver}
    <p class="no-data">Driver "{code}" not found.</p>
  {:else}
    <!-- Driver hero: full-bleed portrait + identity -->
    <div class="driver-hero" style="--team-color:{teamColor}">
      <div class="portrait-col">
        <img
          src="/assets/drivers/{code.toLowerCase()}.png"
          alt={driver.full_name}
          class="driver-portrait"
          onerror={(e) => { (e.currentTarget as HTMLImageElement).style.display='none'; }}
        />
        <div class="portrait-overlay">
          <span class="portrait-number" style="color:{teamColor}">{champPos ? `P${champPos}` : ''}</span>
        </div>
      </div>

      <div class="identity-col">
        <a href="/drivers" class="back-link">← All Drivers</a>

        <div class="identity-main">
          <p class="driver-team-label" style="color:{teamColor}">{driver.team}</p>
          <h1 class="driver-name">{driver.full_name}</h1>
          {#if champPos}
            <p class="driver-standing">P{champPos} in Championship · {totalPts} pts</p>
          {/if}
        </div>

        <!-- Season stat strip -->
        <div class="stat-strip">
          <div class="stat-item">
            <p class="stat-label">Points</p>
            <p class="stat-val tabular" style="color:{teamColor}" use:countUp={totalPts}></p>
          </div>
          <div class="stat-div"></div>
          <div class="stat-item">
            <p class="stat-label">Wins</p>
            <p class="stat-val tabular" use:countUp={wins}></p>
          </div>
          <div class="stat-div"></div>
          <div class="stat-item">
            <p class="stat-label">Podiums</p>
            <p class="stat-val tabular" use:countUp={podiums}></p>
          </div>
          <div class="stat-div"></div>
          <div class="stat-item">
            <p class="stat-label">Best Quali</p>
            <p class="stat-val tabular">{bestQuali === 99 ? '—' : `P${bestQuali}`}</p>
          </div>
        </div>
      </div>
    </div>

    <!-- Points progression -->
    <ChartContainer title="Points Progression" subtitle="Cumulative championship points per round">
      {#snippet children()}
        <LineChart series={ptsSeries} height={260} yLabel="Points" xLabel="Round" xFormat={roundLabel} animated />
      {/snippet}
    </ChartContainer>

    <!-- Finishing positions -->
    <ChartContainer title="Race Finishing Positions" subtitle="Gold = win · Silver = P2 · Bronze = P3 · Red = DNF">
      {#snippet children()}
        <ScatterPlot
          dots={finishDots}
          height={280}
          xLabel="Round"
          yLabel="Finish position"
          xFormat={roundLabel}
          yFormat={(v) => v === 21 ? 'DNF' : `P${v}`}
          yInvert
        />
      {/snippet}
    </ChartContainer>

    <!-- Qualifying vs Race -->
    <ChartContainer title="Qualifying Position vs Race Finish" subtitle="Each dot = one race. Below diagonal = gained positions.">
      {#snippet children()}
        <ScatterPlot
          dots={positionDots}
          height={300}
          xLabel="Qualifying position"
          yLabel="Race finish position"
          xFormat={(v) => `P${Math.round(v)}`}
          yFormat={(v) => `P${Math.round(v)}`}
          xInvert
          yInvert
          refLine
        />
      {/snippet}
    </ChartContainer>

    <!-- Tyre strategy per race -->
    {#if tyreStrategy.length > 0}
      <ChartContainer title="Tyre Strategy" subtitle="Compounds used each race — left to right = stint order">
        {#snippet children()}
          <div class="tyre-grid">
            {#each tyreStrategy as race}
              <div class="tyre-race">
                <span class="tyre-label">{race.label}</span>
                <div class="tyre-compounds">
                  {#each race.compounds as cmp}
                    <span class="tyre-dot" style="background:{COMPOUND_COLORS[cmp] ?? '#888'}" title={cmp}></span>
                  {/each}
                </div>
              </div>
            {/each}
          </div>
        {/snippet}
      </ChartContainer>
    {/if}

    <!-- Pace heatmap across circuits -->
    <ChartContainer title="Pace by Circuit" subtitle="Mean lap time relative to fastest driver — green = most competitive">
      {#snippet children()}
        <SectorHeatmap
          lapSummary={store.lapSummary}
          drivers={[code]}
          rounds={heatmapRounds}
          roundLabels={roundLabels}
          driverColors={driverColorMap}
          height={80}
        />
      {/snippet}
    </ChartContainer>
  {/if}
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

  /* ── Driver hero ──────────────────────────────────────────────── */
  .driver-hero {
    display: grid;
    grid-template-columns: clamp(180px, 24vw, 300px) 1fr;
    gap: 0;
    border-top: 2px solid var(--text-primary);
    border-bottom: 1px solid var(--border);
    min-height: 260px;
  }

  .portrait-col {
    position: relative;
    border-right: 1px solid var(--border);
    border-bottom: 4px solid var(--team-color);
    overflow: hidden;
    background: var(--bg-secondary);
  }

  .driver-portrait {
    width: 100%;
    height: 100%;
    object-fit: cover;
    object-position: top center;
    display: block;
    min-height: 260px;
  }

  .portrait-overlay {
    position: absolute;
    bottom: 16px;
    right: 16px;
    pointer-events: none;
  }

  .portrait-number {
    font-family: var(--font-display);
    font-size: 80px;
    font-weight: 900;
    letter-spacing: -0.04em;
    line-height: 1;
    opacity: 0.15;
  }

  .identity-col {
    padding: 24px 0 24px 32px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: 16px;
  }

  .back-link {
    font-family: var(--font-body);
    font-size: 11px;
    font-weight: 600;
    color: var(--text-muted);
    letter-spacing: 0.04em;
    transition: color var(--transition-fast);
    align-self: flex-start;
  }

  .back-link:hover { color: var(--text-primary); }

  .identity-main { flex: 1; display: flex; flex-direction: column; justify-content: center; }

  .driver-team-label {
    font-family: var(--font-body);
    font-size: 10px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.14em;
    margin-bottom: 6px;
  }

  .driver-name {
    font-family: var(--font-editorial);
    font-size: clamp(36px, 4vw, 56px);
    font-weight: 900;
    letter-spacing: -0.02em;
    line-height: 1.0;
    color: var(--text-primary);
  }

  .driver-standing {
    font-family: var(--font-body);
    font-size: 12px;
    color: var(--text-muted);
    margin-top: 8px;
  }

  /* Stat strip */
  .stat-strip {
    display: flex;
    align-items: stretch;
    gap: 0;
    border-top: 1px solid var(--border);
    padding-top: 20px;
  }

  .stat-item { flex: 1; padding-right: 20px; }
  .stat-item:last-child { padding-right: 0; }

  .stat-div { width: 1px; background: var(--border); margin-right: 20px; flex-shrink: 0; }

  .stat-label {
    font-family: var(--font-body);
    font-size: 9px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.14em;
    color: var(--text-muted);
    margin-bottom: 6px;
  }

  .stat-val {
    font-family: var(--font-display);
    font-size: 36px;
    font-weight: 900;
    letter-spacing: -0.02em;
    line-height: 1;
    color: var(--text-primary);
  }

  .no-data { color: var(--text-muted); padding: 40px 0; }

  @media (max-width: 700px) {
    .page { padding: 24px 20px 60px; gap: 32px; }
    .driver-hero { grid-template-columns: 1fr; min-height: unset; }
    .portrait-col { border-right: none; }
    .driver-portrait { min-height: 200px; max-height: 260px; }
    .identity-col { padding: 20px 0 0; }
    .stat-strip { flex-wrap: wrap; gap: 12px; }
  }

  /* Tyre strategy grid */
  .tyre-grid {
    display: flex;
    flex-wrap: wrap;
    gap: 10px 16px;
  }

  .tyre-race {
    display: flex;
    flex-direction: column;
    gap: 4px;
    align-items: center;
  }

  .tyre-label {
    font-family: var(--font-display);
    font-size: 9px;
    font-weight: 700;
    color: var(--text-muted);
    letter-spacing: 0.06em;
  }

  .tyre-compounds {
    display: flex;
    gap: 3px;
    align-items: center;
  }

  .tyre-dot {
    width: 10px;
    height: 10px;
    border-radius: 50%;
    flex-shrink: 0;
  }
</style>
