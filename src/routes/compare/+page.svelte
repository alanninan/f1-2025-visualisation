<script lang="ts">
  import { store, getTeamColor, getDriverColor, getRaceAbbr } from '$lib/data/index.svelte.js';
  import ChartContainer from '$lib/components/ui/ChartContainer.svelte';
  import LineChart from '$lib/components/charts/LineChart.svelte';
  import BoxPlot from '$lib/components/charts/BoxPlot.svelte';
  import { formatLapTime } from '$lib/utils/format.js';
  import { fade } from 'svelte/transition';
  import { countUp } from '$lib/utils/countUp.js';

  // All drivers that have race results, ordered by final championship position
  const finalRound = $derived(Math.max(...store.championship.map(e => e.round)));

  const driverRoster = $derived(
    store.championship
      .filter(e => e.round === finalRound)
      .sort((a, b) => a.championship_position - b.championship_position)
      .map(e => ({ code: e.driver, name: e.driver_name, team: e.team }))
  );

  let codeA = $state('NOR');
  let codeB = $state('VER');

  const driverA = $derived(store.drivers.find(d => d.code === codeA));
  const driverB = $derived(store.drivers.find(d => d.code === codeB));
  const colorA  = $derived(getTeamColor(driverA?.team ?? ''));
  const colorB  = $derived(getTeamColor(driverB?.team ?? ''));

  function lastName(code: string): string {
    return store.drivers.find(d => d.code === code)?.full_name?.split(' ').pop() ?? code;
  }

  // Shared rounds where both drivers have race results
  const sharedRounds = $derived(
    store.races
      .map(r => r.round)
      .filter(round => {
        const a = store.raceResults.find(r => r.round === round && r.driver === codeA);
        const b = store.raceResults.find(r => r.round === round && r.driver === codeB);
        return a != null && b != null;
      })
  );

  // Qualifying H2H
  const qualiH2h = $derived.by(() => {
    let winsA = 0, winsB = 0;
    for (const round of sharedRounds) {
      const qa = store.qualifying.find(q => q.driver === codeA && q.round === round);
      const qb = store.qualifying.find(q => q.driver === codeB && q.round === round);
      if (qa?.position != null && qb?.position != null) {
        if (qa.position < qb.position) winsA++;
        else if (qb.position < qa.position) winsB++;
      }
    }
    return { winsA, winsB };
  });

  // Race H2H (among finishers — both must have a position)
  const raceH2h = $derived.by(() => {
    let winsA = 0, winsB = 0;
    for (const round of sharedRounds) {
      const ra = store.raceResults.find(r => r.driver === codeA && r.round === round);
      const rb = store.raceResults.find(r => r.driver === codeB && r.round === round);
      if (ra?.position != null && rb?.position != null) {
        if (ra.position < rb.position) winsA++;
        else if (rb.position < ra.position) winsB++;
      }
    }
    return { winsA, winsB };
  });

  // Season totals
  const statsA = $derived({
    pts:     store.championship.filter(e => e.driver === codeA).reduce((m, e) => Math.max(m, e.cumulative_points), 0),
    wins:    store.raceResults.filter(r => r.driver === codeA && r.position === 1).length,
    podiums: store.raceResults.filter(r => r.driver === codeA && (r.position ?? 99) <= 3).length,
    champPos: store.championship.find(e => e.driver === codeA && e.round === finalRound)?.championship_position ?? null,
    avgQuali: (() => {
      const qs = store.qualifying.filter(q => q.driver === codeA && q.position != null);
      return qs.length ? qs.reduce((s, q) => s + (q.position ?? 0), 0) / qs.length : null;
    })(),
  });

  const statsB = $derived({
    pts:     store.championship.filter(e => e.driver === codeB).reduce((m, e) => Math.max(m, e.cumulative_points), 0),
    wins:    store.raceResults.filter(r => r.driver === codeB && r.position === 1).length,
    podiums: store.raceResults.filter(r => r.driver === codeB && (r.position ?? 99) <= 3).length,
    champPos: store.championship.find(e => e.driver === codeB && e.round === finalRound)?.championship_position ?? null,
    avgQuali: (() => {
      const qs = store.qualifying.filter(q => q.driver === codeB && q.position != null);
      return qs.length ? qs.reduce((s, q) => s + (q.position ?? 0), 0) / qs.length : null;
    })(),
  });

  // Lap time BoxPlot — season-wide consistency comparison
  const boxData = $derived.by(() => {
    const result = [];
    for (const code of [codeA, codeB]) {
      const s = store.lapSummary.find(ls => ls.driver === code && ls.compound === 'ALL');
      if (s) result.push({ key: code, label: code, color: code === codeA ? colorA : colorB, min: s.min, q1: s.q1, median: s.median, q3: s.q3, max: s.max, mean: s.mean });
    }
    return result;
  });

  // Circuit-by-circuit breakdown for shared rounds
  const circuitRows = $derived(
    sharedRounds.map(round => {
      const ra = store.raceResults.find(r => r.round === round && r.driver === codeA);
      const rb = store.raceResults.find(r => r.round === round && r.driver === codeB);
      const qa = store.qualifying.find(q => q.round === round && q.driver === codeA);
      const qb = store.qualifying.find(q => q.round === round && q.driver === codeB);
      return {
        round,
        label: store.races.find(r => r.round === round)?.name ?? `R${round}`,
        gridA: qa?.position ?? null, finishA: ra?.position ?? null, ptsA: ra?.points ?? 0,
        gridB: qb?.position ?? null, finishB: rb?.position ?? null, ptsB: rb?.points ?? 0,
      };
    })
  );

  // Points progression chart
  function roundLabel(r: number): string {
    const race = store.races.find(rc => rc.round === r);
    return race ? getRaceAbbr(race.name) : String(r);
  }

  const ptsSeries = $derived([
    {
      key: codeA, label: codeA, color: colorA,
      points: store.championship.filter(e => e.driver === codeA).sort((a, b) => a.round - b.round).map(e => ({ x: e.round, y: e.cumulative_points })),
    },
    {
      key: codeB, label: codeB, color: colorB,
      points: store.championship.filter(e => e.driver === codeB).sort((a, b) => a.round - b.round).map(e => ({ x: e.round, y: e.cumulative_points })),
    },
  ]);

  // Swap drivers
  let swapping = $state(false);
  function swap() {
    swapping = true;
    const tmp = codeA;
    codeA = codeB;
    codeB = tmp;
    setTimeout(() => { swapping = false; }, 400);
  }
</script>

<svelte:head><title>F1 2025 — Compare Drivers</title></svelte:head>

<div class="page">
  <div class="page-header">
    <p class="issue-label">Driver Comparison</p>
    <h1 class="page-title">Compare</h1>
  </div>

  <!-- Driver selector: two dropdowns -->
  <div class="selector-row">
    <div class="selector-side">
      <label class="selector-label" for="sel-a">Driver A</label>
      <select id="sel-a" class="driver-select" bind:value={codeA}
        style="border-bottom-color:{colorA}">
        {#each driverRoster as d}
          <option value={d.code} disabled={d.code === codeB}>{d.code} — {d.name}</option>
        {/each}
      </select>
    </div>

    <button class="swap-btn" class:swapping onclick={swap} title="Swap drivers">⇄</button>

    <div class="selector-side selector-side-b">
      <label class="selector-label" for="sel-b">Driver B</label>
      <select id="sel-b" class="driver-select" bind:value={codeB}
        style="border-bottom-color:{colorB}">
        {#each driverRoster as d}
          <option value={d.code} disabled={d.code === codeA}>{d.code} — {d.name}</option>
        {/each}
      </select>
    </div>
  </div>

  <!-- Fight card: two giant portraits facing each other -->
  <div class="fight-card" style="--ca:{colorA};--cb:{colorB}">
    <!-- Driver A -->
    <div class="fighter fighter-a">
      <a href="/drivers/{codeA}" class="fighter-link">
        {#key codeA}
          <div class="fighter-img-wrap" transition:fade={{ duration: 220 }}>
            <img
              src="/assets/drivers/{codeA.toLowerCase()}.png"
              alt={codeA}
              class="fighter-img"
              onerror={(e) => { (e.currentTarget as HTMLImageElement).style.display='none'; }}
            />
            <div class="fighter-overlay overlay-a"></div>
          </div>
        {/key}
      </a>
      <div class="fighter-name-block">
        <span class="fighter-code" style="color:{colorA}">{codeA}</span>
        <span class="fighter-surname">{lastName(codeA)}</span>
        <span class="fighter-team" style="color:{colorA}">{driverA?.team ?? ''}</span>
      </div>
    </div>

    <!-- VS column -->
    <div class="vs-col">
      <div class="vs-badge">VS</div>
      <div class="shared-note">{sharedRounds.length} shared rounds</div>
    </div>

    <!-- Driver B (mirrored) -->
    <div class="fighter fighter-b">
      <a href="/drivers/{codeB}" class="fighter-link">
        {#key codeB}
          <div class="fighter-img-wrap mirrored" transition:fade={{ duration: 220 }}>
            <img
              src="/assets/drivers/{codeB.toLowerCase()}.png"
              alt={codeB}
              class="fighter-img"
              onerror={(e) => { (e.currentTarget as HTMLImageElement).style.display='none'; }}
            />
            <div class="fighter-overlay overlay-b"></div>
          </div>
        {/key}
      </a>
      <div class="fighter-name-block name-right">
        <span class="fighter-code" style="color:{colorB}">{codeB}</span>
        <span class="fighter-surname">{lastName(codeB)}</span>
        <span class="fighter-team" style="color:{colorB}">{driverB?.team ?? ''}</span>
      </div>
    </div>
  </div>

  <!-- H2H battle stats -->
  <div class="battle-stats">
    <!-- Qualifying -->
    <div class="battle-row">
      <div class="battle-score score-a">
        <span class="score-num" style="color:{colorA}" use:countUp={qualiH2h.winsA}></span>
      </div>
      <div class="battle-center">
        <span class="battle-label">QUALIFYING</span>
        <div class="battle-bar">
          <div class="bar-seg" style="width:{(qualiH2h.winsA / (qualiH2h.winsA + qualiH2h.winsB || 1) * 100).toFixed(1)}%;background:{colorA}"></div>
          <div class="bar-seg" style="width:{(qualiH2h.winsB / (qualiH2h.winsA + qualiH2h.winsB || 1) * 100).toFixed(1)}%;background:{colorB}"></div>
        </div>
        {#if store.h2h.find(h => (h.driver_a === codeA && h.driver_b === codeB) || (h.driver_a === codeB && h.driver_b === codeA))?.avg_quali_gap_sec != null}
          {#each [store.h2h.find(h => (h.driver_a === codeA && h.driver_b === codeB) || (h.driver_a === codeB && h.driver_b === codeA))!.avg_quali_gap_sec!] as gap}
            <span class="gap-note">avg gap {Math.abs(gap).toFixed(3)}s</span>
          {/each}
        {/if}
      </div>
      <div class="battle-score score-b">
        <span class="score-num" style="color:{colorB}" use:countUp={qualiH2h.winsB}></span>
      </div>
    </div>

    <!-- Race -->
    <div class="battle-row">
      <div class="battle-score score-a">
        <span class="score-num" style="color:{colorA}" use:countUp={raceH2h.winsA}></span>
      </div>
      <div class="battle-center">
        <span class="battle-label">RACE FINISH</span>
        <div class="battle-bar">
          <div class="bar-seg" style="width:{(raceH2h.winsA / (raceH2h.winsA + raceH2h.winsB || 1) * 100).toFixed(1)}%;background:{colorA}"></div>
          <div class="bar-seg" style="width:{(raceH2h.winsB / (raceH2h.winsA + raceH2h.winsB || 1) * 100).toFixed(1)}%;background:{colorB}"></div>
        </div>
      </div>
      <div class="battle-score score-b">
        <span class="score-num" style="color:{colorB}" use:countUp={raceH2h.winsB}></span>
      </div>
    </div>

    <!-- Season stats grid -->
    <div class="season-grid">
      {#each [
        { label: 'Champ. Pos', a: statsA.champPos ? `P${statsA.champPos}` : '—', b: statsB.champPos ? `P${statsB.champPos}` : '—', better: statsA.champPos != null && statsB.champPos != null ? (statsA.champPos < statsB.champPos ? 'a' : statsA.champPos > statsB.champPos ? 'b' : '') : '' },
        { label: 'Points', a: String(statsA.pts), b: String(statsB.pts), better: statsA.pts > statsB.pts ? 'a' : statsA.pts < statsB.pts ? 'b' : '' },
        { label: 'Wins', a: String(statsA.wins), b: String(statsB.wins), better: statsA.wins > statsB.wins ? 'a' : statsA.wins < statsB.wins ? 'b' : '' },
        { label: 'Podiums', a: String(statsA.podiums), b: String(statsB.podiums), better: statsA.podiums > statsB.podiums ? 'a' : statsA.podiums < statsB.podiums ? 'b' : '' },
        { label: 'Avg Quali', a: statsA.avgQuali ? `P${statsA.avgQuali.toFixed(1)}` : '—', b: statsB.avgQuali ? `P${statsB.avgQuali.toFixed(1)}` : '—', better: statsA.avgQuali != null && statsB.avgQuali != null ? (statsA.avgQuali < statsB.avgQuali ? 'a' : statsA.avgQuali > statsB.avgQuali ? 'b' : '') : '' },
      ] as row}
        <div class="sg-val sg-val-a" class:sg-winner={row.better === 'a'} style={row.better === 'a' ? `color:${colorA}` : ''}>
          {row.a}
        </div>
        <div class="sg-label">{row.label}</div>
        <div class="sg-val sg-val-b" class:sg-winner={row.better === 'b'} style={row.better === 'b' ? `color:${colorB}` : ''}>
          {row.b}
        </div>
      {/each}
    </div>
  </div>

  <!-- Points progression -->
  <ChartContainer title="Points Progression" subtitle="Cumulative championship points across the season">
    {#snippet children()}
      <LineChart series={ptsSeries} height={280} yLabel="Points" xLabel="Round" xFormat={roundLabel} animated />
      <div class="legend-row">
        {#each ptsSeries as s}
          <div class="legend-item">
            <span class="dot" style="background:{s.color}"></span>
            <a href="/drivers/{s.key}" class="legend-link">{s.label}</a>
          </div>
        {/each}
      </div>
    {/snippet}
  </ChartContainer>

  <!-- Lap time consistency -->
  {#if boxData.length === 2}
    <ChartContainer title="Lap Time Consistency" subtitle="Season-wide race lap time distributions">
      {#snippet children()}
        <BoxPlot data={boxData} height={260} yLabel="Lap time" yFormat={formatLapTime} />
      {/snippet}
    </ChartContainer>
  {/if}

  <!-- Circuit-by-Circuit dumbbell chart -->
  {#if circuitRows.length > 0}
    <ChartContainer title="Circuit-by-Circuit" subtitle="Dumbbell = finishing position per driver · left = better · connected line shows gap">
      {#snippet children()}
        {@const PAD = { top: 8, right: 48, bottom: 8, left: 48 }}
        {@const ROW_H = 28}
        {@const chartH = PAD.top + circuitRows.length * ROW_H + PAD.bottom}
        {@const chartW = 680}
        {@const innerW = chartW - PAD.left - PAD.right}
        {@const pos2x = (pos: number | null) => pos != null ? (1 - (pos - 1) / 19) * innerW : -1}
        <svg width="100%" viewBox="0 0 {chartW} {chartH}" style="overflow:visible">
          <!-- X axis: P1 (left) to P20 (right), inverted -->
          <g transform="translate({PAD.left},{PAD.top})">
            {#each [1, 5, 10, 15, 20] as p}
              <line x1={pos2x(p)} x2={pos2x(p)} y1={0} y2={circuitRows.length * ROW_H} stroke="var(--grid-line)" stroke-dasharray="3 3" />
              <text x={pos2x(p)} y={circuitRows.length * ROW_H + 14} text-anchor="middle" font-size="8.5" fill="var(--axis-color)" font-family="var(--font-body)">P{p}</text>
            {/each}

            {#each circuitRows as row, i}
              {@const y = i * ROW_H + ROW_H / 2}
              {@const xA = pos2x(row.finishA)}
              {@const xB = pos2x(row.finishB)}
              {@const aWins = (row.finishA ?? 99) < (row.finishB ?? 99)}

              <!-- Circuit label left -->
              <text x={-8} y={y} dy="0.35em" text-anchor="end" font-size="9.5" font-weight="700" fill="var(--text-muted)" font-family="var(--font-display)">{getRaceAbbr(row.label)}</text>

              {#if xA >= 0 && xB >= 0}
                <!-- Connecting line -->
                <line x1={xA} x2={xB} y1={y} y2={y} stroke="var(--border)" stroke-width={1.5} />

                <!-- Driver A dot -->
                <circle cx={xA} cy={y} r={6} fill={colorA} opacity={aWins ? 1 : 0.4} />
                <!-- Driver B dot -->
                <circle cx={xB} cy={y} r={6} fill={colorB} opacity={!aWins && row.finishA !== row.finishB ? 1 : 0.4} />

                <!-- Points labels outside -->
                <text x={-38} y={y} dy="0.35em" text-anchor="start" font-size="8.5" fill={colorA} font-family="var(--font-display)" font-weight="700">{row.ptsA}pt</text>
                <text x={innerW + 6} y={y} dy="0.35em" text-anchor="start" font-size="8.5" fill={colorB} font-family="var(--font-display)" font-weight="700">{row.ptsB}pt</text>
              {:else if xA >= 0}
                <circle cx={xA} cy={y} r={6} fill={colorA} opacity={0.9} />
              {:else if xB >= 0}
                <circle cx={xB} cy={y} r={6} fill={colorB} opacity={0.9} />
              {/if}
            {/each}
          </g>
        </svg>
        <!-- Legend -->
        <div style="display:flex;gap:16px;margin-top:6px;font-size:11px">
          <div style="display:flex;align-items:center;gap:6px">
            <span style="width:10px;height:10px;border-radius:50%;background:{colorA}"></span>
            <span style="color:var(--text-secondary)">{codeA} — bright = race winner between the two</span>
          </div>
          <div style="display:flex;align-items:center;gap:6px">
            <span style="width:10px;height:10px;border-radius:50%;background:{colorB}"></span>
            <span style="color:var(--text-secondary)">{codeB}</span>
          </div>
          <span style="margin-left:auto;color:var(--text-muted);font-size:10px">Left labels = {codeA} pts · right = {codeB} pts</span>
        </div>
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

  /* ── Header ──────────────────────────────────────────────────── */
  .page-header { border-left: 3px solid var(--accent); padding-left: 16px; }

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

  /* ── Selector row ────────────────────────────────────────────── */
  .selector-row {
    display: grid;
    grid-template-columns: 1fr auto 1fr;
    align-items: end;
    gap: 20px;
    padding: 16px 0;
    border-top: 1px solid var(--border);
    border-bottom: 1px solid var(--border);
  }

  .selector-side { display: flex; flex-direction: column; gap: 6px; }
  .selector-side-b { text-align: right; align-items: flex-end; }

  .selector-label {
    font-family: var(--font-body);
    font-size: 9px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.14em;
    color: var(--text-muted);
  }

  .driver-select {
    font-family: var(--font-display);
    font-size: 15px;
    font-weight: 700;
    color: var(--text-primary);
    background: none;
    border: none;
    border-bottom: 2px solid var(--border);
    padding: 4px 0;
    cursor: pointer;
    outline: none;
    min-width: 240px;
    transition: border-color var(--transition-fast);
  }

  .driver-select:focus { border-bottom-color: var(--text-primary); }

  .swap-btn {
    background: none;
    border: 1px solid var(--border);
    color: var(--text-muted);
    font-size: 18px;
    padding: 6px 12px;
    cursor: pointer;
    transition: color var(--transition-fast), border-color var(--transition-fast), transform 0.35s cubic-bezier(0.4, 0, 0.2, 1);
    line-height: 1;
    margin-bottom: 2px;
  }

  .swap-btn:hover { color: var(--text-primary); border-color: var(--border-hover); }
  .swap-btn.swapping { transform: rotate(180deg); }

  /* ── Fight card ──────────────────────────────────────────────── */
  .fight-card {
    display: grid;
    grid-template-columns: 1fr auto 1fr;
    gap: 0;
    border-top: 2px solid var(--text-primary);
    border-bottom: 1px solid var(--border);
  }

  .fighter {
    display: flex;
    flex-direction: column;
  }

  .fighter-link { display: block; }

  .fighter-img-wrap {
    position: relative;
    width: 100%;
    height: 280px;
    overflow: hidden;
    background: var(--bg-secondary);
  }

  .fighter-img-wrap.mirrored { transform: scaleX(-1); }

  .fighter-img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    object-position: top center;
    display: block;
  }

  /* subtle gradient overlay anchoring team color at bottom */
  .fighter-overlay {
    position: absolute;
    bottom: 0;
    left: 0;
    right: 0;
    height: 6px;
  }

  .overlay-a { background: var(--ca); }
  .overlay-b { background: var(--cb); }

  .fighter-name-block {
    display: flex;
    flex-direction: column;
    gap: 2px;
    padding: 14px 0 20px;
  }

  .fighter-b .fighter-name-block { align-items: flex-end; }

  .fighter-code {
    font-family: var(--font-display);
    font-size: 28px;
    font-weight: 900;
    letter-spacing: 0.02em;
    line-height: 1;
  }

  .fighter-surname {
    font-family: var(--font-editorial);
    font-size: clamp(22px, 3vw, 36px);
    font-weight: 700;
    color: var(--text-primary);
    line-height: 1;
    letter-spacing: -0.01em;
  }

  .fighter-team {
    font-family: var(--font-body);
    font-size: 10px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.12em;
    margin-top: 4px;
  }

  /* VS column */
  .vs-col {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    padding: 0 24px;
    gap: 8px;
  }

  .vs-badge {
    font-family: var(--font-display);
    font-size: 14px;
    font-weight: 900;
    letter-spacing: 0.12em;
    color: var(--text-muted);
    border: 1px solid var(--border);
    padding: 6px 10px;
  }

  .shared-note {
    font-family: var(--font-body);
    font-size: 9px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: var(--text-muted);
    writing-mode: vertical-rl;
    text-orientation: mixed;
  }

  /* ── Battle stats ────────────────────────────────────────────── */
  .battle-stats {
    display: flex;
    flex-direction: column;
    gap: 0;
    border-top: 2px solid var(--text-primary);
    border-bottom: 1px solid var(--border);
  }

  .battle-row {
    display: grid;
    grid-template-columns: 80px 1fr 80px;
    align-items: center;
    gap: 20px;
    padding: 16px 0;
    border-bottom: 1px solid var(--border);
  }

  .battle-row:last-child { border-bottom: none; }

  .battle-score { display: flex; align-items: center; }
  .score-a { justify-content: flex-end; }
  .score-b { justify-content: flex-start; }

  .score-num {
    font-family: var(--font-display);
    font-size: 48px;
    font-weight: 900;
    letter-spacing: -0.03em;
    line-height: 1;
  }

  .battle-center {
    display: flex;
    flex-direction: column;
    gap: 6px;
    align-items: center;
  }

  .battle-label {
    font-family: var(--font-body);
    font-size: 9px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.14em;
    color: var(--text-muted);
  }

  .battle-bar {
    width: 100%;
    height: 6px;
    display: flex;
    background: var(--bg-secondary);
  }

  .bar-seg { height: 100%; transition: width 400ms cubic-bezier(.4,0,.2,1); }

  .gap-note {
    font-family: var(--font-body);
    font-size: 10px;
    color: var(--text-muted);
  }

  /* Season stats comparison grid */
  .season-grid {
    display: grid;
    grid-template-columns: 1fr auto 1fr;
    gap: 0;
    padding: 20px 0;
    border-top: 1px solid var(--border);
  }

  .sg-val {
    font-family: var(--font-display);
    font-size: 22px;
    font-weight: 900;
    color: var(--text-secondary);
    padding: 10px 0;
    border-bottom: 1px solid var(--border);
    transition: color var(--transition-fast);
  }

  .sg-val:nth-last-child(-n+3) { border-bottom: none; }

  .sg-val-a { text-align: right; padding-right: 24px; }
  .sg-val-b { text-align: left;  padding-left: 24px; }
  .sg-winner { font-size: 26px; }

  .sg-label {
    font-family: var(--font-body);
    font-size: 9px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.12em;
    color: var(--text-muted);
    text-align: center;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 10px 16px;
    border-bottom: 1px solid var(--border);
    border-left: 1px solid var(--border);
    border-right: 1px solid var(--border);
  }

  .sg-label:nth-last-child(-n+3) { border-bottom: none; }

  /* ── Points chart legend ─────────────────────────────────────── */
  .legend-row {
    display: flex;
    gap: 16px;
    padding-top: 12px;
    border-top: 1px solid var(--border);
    margin-top: 12px;
  }

  .legend-item { display: flex; align-items: center; gap: 6px; }
  .dot { width: 8px; height: 8px; border-radius: 50%; flex-shrink: 0; }
  .legend-link { font-size: 12px; color: var(--text-secondary); transition: color var(--transition-fast); }
  .legend-link:hover { color: var(--text-primary); }

  @media (max-width: 768px) {
    .page { padding: 24px 20px 60px; gap: 32px; }
    .selector-row { grid-template-columns: 1fr; }
    .selector-side-b { align-items: flex-start; text-align: left; }
    .swap-btn { display: none; }
    .fight-card { grid-template-columns: 1fr auto 1fr; }
    .vs-col { padding: 0 12px; }
    .vs-col .shared-note { display: none; }
    .score-num { font-size: 36px; }
    .season-grid { font-size: 18px; }
  }
</style>
