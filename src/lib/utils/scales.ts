import * as d3 from 'd3';

export type Margin = { top: number; right: number; bottom: number; left: number };

export const DEFAULT_MARGIN: Margin = { top: 16, right: 24, bottom: 40, left: 56 };

export function innerDims(width: number, height: number, margin: Margin) {
  return {
    innerWidth: width - margin.left - margin.right,
    innerHeight: height - margin.top - margin.bottom,
  };
}

/** Create a linear scale from a numeric array */
export function linearScale(
  domain: [number, number],
  range: [number, number],
  nice = true,
): d3.ScaleLinear<number, number> {
  const s = d3.scaleLinear().domain(domain).range(range);
  return nice ? s.nice() : s;
}

/** Create a band scale from string keys */
export function bandScale(
  domain: string[],
  range: [number, number],
  padding = 0.2,
): d3.ScaleBand<string> {
  return d3.scaleBand().domain(domain).range(range).padding(padding);
}

/** Auto-ticks for time axis (rounds 1-24) */
export function roundTicks(maxRound: number): number[] {
  if (maxRound <= 12) return d3.range(1, maxRound + 1);
  return d3.range(1, maxRound + 1, 2);
}
