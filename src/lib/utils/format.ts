/** Convert seconds → "1:21.456" */
export function formatLapTime(seconds: number | null | undefined): string {
  if (seconds == null) return '—';
  const mins = Math.floor(seconds / 60);
  const secs = (seconds % 60).toFixed(3);
  return mins > 0 ? `${mins}:${secs.padStart(6, '0')}` : secs;
}

/** "423 pts" */
export function formatPoints(pts: number | null | undefined): string {
  if (pts == null) return '—';
  return `${pts} pts`;
}

/** "P1", "P2", "DNF", "—" */
export function formatPosition(pos: number | null | undefined, status?: string): string {
  if (pos == null) return status?.toUpperCase() === 'DNF' ? 'DNF' : '—';
  return `P${pos}`;
}

/** "+12.345s" or "WINNER" */
export function formatGap(seconds: number | null | undefined): string {
  if (seconds == null || seconds === 0) return 'WINNER';
  return `+${seconds.toFixed(3)}s`;
}

/** "1.234s" delta */
export function formatDelta(seconds: number): string {
  return `${seconds >= 0 ? '+' : ''}${seconds.toFixed(3)}s`;
}

/** Ordinal: 1 → "1st", 2 → "2nd" */
export function ordinal(n: number): string {
  const s = ['th', 'st', 'nd', 'rd'];
  const v = n % 100;
  return n + (s[(v - 20) % 10] || s[v] || s[0]);
}

/** Compact number: 12345 → "12.3k" */
export function compactNum(n: number): string {
  if (n >= 1000) return `${(n / 1000).toFixed(1)}k`;
  return String(n);
}

/** Sector time: always shows as "26.123" */
export function formatSector(s: number | null | undefined): string {
  if (s == null) return '—';
  return s.toFixed(3);
}
