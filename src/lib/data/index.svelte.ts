// ── Types ─────────────────────────────────────────────────────────────────

export interface Race {
  round: number;
  name: string;
  country: string;
  circuit: string;
  date: string;
  is_sprint_weekend: boolean;
  total_laps: number | null;
  weather: { air_temp_c: number | null; track_temp_c: number | null; humidity_pct: number | null; wind_speed_ms: number | null } | null;
}

export interface RaceResult {
  round: number;
  driver: string;
  driver_name: string;
  team: string;
  grid: number | null;
  position: number | null;
  points: number;
  status: string;
  race_time_sec: number | null;
  fastest_lap_sec: number | null;
  avg_lap_sec: number | null;
  median_lap_sec: number | null;
  lap_time_std: number | null;
  pit_stops: number;
  positions_gained: number | null;
}

export interface QualifyingResult {
  round: number;
  driver: string;
  team: string;
  position: number | null;
  q1_sec: number | null;
  q2_sec: number | null;
  q3_sec: number | null;
}

export interface SprintResult {
  round: number;
  driver: string;
  team: string;
  sprint_grid: number | null;
  sprint_position: number | null;
  sprint_points: number;
}

export interface LapSummary {
  round: number;
  driver: string;
  team: string;
  compound: string;
  min: number;
  q1: number;
  median: number;
  q3: number;
  max: number;
  mean: number;
  std: number;
  count: number;
}

export interface LapTime {
  round: number;
  driver: string;
  team: string;
  lap_number: number | null;
  lap_time_sec: number | null;
  sector1_sec: number | null;
  sector2_sec: number | null;
  sector3_sec: number | null;
  compound: string | null;
  tyre_life: number | null;
  stint: number | null;
  is_pit_in_lap: boolean;
  is_pit_out_lap: boolean;
  position: number | null;
}

export interface RacePosition {
  round: number;
  driver: string;
  lap_number: number;
  position: number;
}

export interface ChampionshipEntry {
  round: number;
  driver: string;
  driver_name: string;
  team: string;
  points_this_round: number;
  cumulative_points: number;
  championship_position: number;
}

export interface ConstructorEntry {
  round: number;
  team: string;
  points_this_round: number;
  cumulative_points: number;
  championship_position: number;
}

export interface PitStop {
  round: number;
  driver: string;
  team: string;
  stop_number: number;
  lap: number | null;
  compound_from: string | null;
  compound_to: string | null;
  duration_sec: number | null;
}

export interface DriverMeta {
  code: string;
  full_name: string;
  team: string;
}

export interface HeadToHead {
  team: string;
  driver_a: string;
  driver_b: string;
  qualifying_h2h: Record<string, number>;
  race_h2h: Record<string, number>;
  avg_quali_gap_sec: number | null;
  total_points: Record<string, number>;
}

// ── Svelte 5 reactive state stores ────────────────────────────────────────

let _races = $state<Race[]>([]);
let _raceResults = $state<RaceResult[]>([]);
let _qualifying = $state<QualifyingResult[]>([]);
let _championship = $state<ChampionshipEntry[]>([]);
let _constructors = $state<ConstructorEntry[]>([]);
let _drivers = $state<DriverMeta[]>([]);
let _h2h = $state<HeadToHead[]>([]);
let _lapSummary = $state<LapSummary[]>([]);
let _lapTimes = $state<LapTime[]>([]);
let _lapTimesLoading = $state(false);
let _lapTimesReady = $state(false);
let _racePositions = $state<RacePosition[]>([]);
let _racePositionsLoading = $state(false);
let _racePositionsReady = $state(false);
let _sprint = $state<SprintResult[]>([]);
let _pitStops = $state<PitStop[]>([]);
let _loaded = $state(false);

export const store = {
  get races() { return _races; },
  get raceResults() { return _raceResults; },
  get qualifying() { return _qualifying; },
  get championship() { return _championship; },
  get constructors() { return _constructors; },
  get drivers() { return _drivers; },
  get h2h() { return _h2h; },
  get lapSummary() { return _lapSummary; },
  get lapTimes() { return _lapTimes; },
  get lapTimesLoading() { return _lapTimesLoading; },
  get lapTimesReady() { return _lapTimesReady; },
  get racePositions() { return _racePositions; },
  get racePositionsLoading() { return _racePositionsLoading; },
  get racePositionsReady() { return _racePositionsReady; },
  get sprint() { return _sprint; },
  get pitStops() { return _pitStops; },
  get loaded() { return _loaded; },
};

// ── Data fetcher ──────────────────────────────────────────────────────────

async function fetchJSON<T>(path: string): Promise<T> {
  const res = await fetch(path);
  if (!res.ok) throw new Error(`Failed to fetch ${path}: ${res.status}`);
  return res.json() as Promise<T>;
}

export async function loadEagerData(): Promise<void> {
  if (_loaded) return;
  const [races, raceResults, qualifying, championship, constructors, drivers, h2h, lapSummary] =
    await Promise.all([
      fetchJSON<Race[]>('/data/races.json'),
      fetchJSON<RaceResult[]>('/data/race_results.json'),
      fetchJSON<QualifyingResult[]>('/data/qualifying_results.json'),
      fetchJSON<ChampionshipEntry[]>('/data/championship_progression.json'),
      fetchJSON<ConstructorEntry[]>('/data/constructor_championship.json'),
      fetchJSON<DriverMeta[]>('/data/driver_metadata.json'),
      fetchJSON<HeadToHead[]>('/data/head_to_head.json'),
      fetchJSON<LapSummary[]>('/data/lap_times_summary.json'),
    ]);
  _races = races;
  _raceResults = raceResults;
  _qualifying = qualifying;
  _championship = championship;
  _constructors = constructors;
  _drivers = drivers;
  _h2h = h2h;
  _lapSummary = lapSummary;
  _loaded = true;
}

export async function loadLapTimes(): Promise<void> {
  if (_lapTimesReady || _lapTimesLoading) return;
  _lapTimesLoading = true;
  try {
    _lapTimes = await fetchJSON<LapTime[]>('/data/lap_times.json');
    _lapTimesReady = true;
  } finally {
    _lapTimesLoading = false;
  }
}

export async function loadRacePositions(): Promise<void> {
  if (_racePositionsReady || _racePositionsLoading) return;
  _racePositionsLoading = true;
  try {
    _racePositions = await fetchJSON<RacePosition[]>('/data/race_positions.json');
    _racePositionsReady = true;
  } finally {
    _racePositionsLoading = false;
  }
}

export async function loadOnDemand(): Promise<void> {
  const [sprint, pitStops] = await Promise.all([
    fetchJSON<SprintResult[]>('/data/sprint_results.json'),
    fetchJSON<PitStop[]>('/data/pit_stops.json'),
  ]);
  _sprint = sprint;
  _pitStops = pitStops;
}

// ── Helper functions ──────────────────────────────────────────────────────

// Official 2025 team colors (source: team liveries)
const TEAM_COLORS: Record<string, string> = {
  'McLaren':         '#FF8000',
  'Red Bull Racing': '#3671C6',
  'Ferrari':         '#E8002D',
  'Mercedes':        '#27F4D2',
  'Aston Martin':    '#229971',
  'Alpine':          '#FF87BC',
  'Williams':        '#64C4FF',
  'Racing Bulls':    '#6692FF',
  'Haas':            '#B6BABD',
  'Kick Sauber':     '#52E252',
};

export function getTeamColor(team: string): string {
  return TEAM_COLORS[team] ?? '#9498AD';
}

export function getDriverColor(code: string): string {
  const driver = _drivers.find(d => d.code === code);
  if (driver) return getTeamColor(driver.team);
  return '#9498AD';
}

export function getDriversByTeam(team: string): DriverMeta[] {
  return _drivers.filter(d => d.team === team);
}

export function getRaceByRound(round: number): Race | undefined {
  return _races.find(r => r.round === round);
}

export function getDriverName(code: string): string {
  return _drivers.find(d => d.code === code)?.full_name ?? code;
}

export function getDriverTeam(code: string): string {
  return _drivers.find(d => d.code === code)?.team ?? '';
}

// Short GP name abbreviations
const GP_ABBR: Record<string, string> = {
  'Australian Grand Prix':       'AUS',
  'Chinese Grand Prix':          'CHN',
  'Japanese Grand Prix':         'JPN',
  'Bahrain Grand Prix':          'BAH',
  'Saudi Arabian Grand Prix':    'SAU',
  'Miami Grand Prix':            'MIA',
  'Emilia Romagna Grand Prix':   'EMI',
  'Monaco Grand Prix':           'MON',
  'Spanish Grand Prix':          'ESP',
  'Canadian Grand Prix':         'CAN',
  'Austrian Grand Prix':         'AUT',
  'British Grand Prix':          'GBR',
  'Belgian Grand Prix':          'BEL',
  'Hungarian Grand Prix':        'HUN',
  'Dutch Grand Prix':            'NED',
  'Italian Grand Prix':          'ITA',
  'Azerbaijan Grand Prix':       'AZE',
  'Singapore Grand Prix':        'SGP',
  'United States Grand Prix':    'USA',
  'Mexico City Grand Prix':      'MEX',
  'São Paulo Grand Prix':        'BRA',
  'Las Vegas Grand Prix':        'LVG',
  'Qatar Grand Prix':            'QAT',
  'Abu Dhabi Grand Prix':        'ABU',
};

export function getRaceAbbr(name: string): string {
  return GP_ABBR[name] ?? name.slice(0, 3).toUpperCase();
}

export { TEAM_COLORS };
