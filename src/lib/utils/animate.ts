/** cubicOut easing */
export function cubicOut(t: number): number {
  const f = t - 1;
  return f * f * f + 1;
}

/** cubicInOut */
export function cubicInOut(t: number): number {
  return t < 0.5 ? 4 * t * t * t : 0.5 * Math.pow(2 * t - 2, 3) + 1;
}

/** Linear interpolate */
export function lerp(a: number, b: number, t: number): number {
  return a + (b - a) * t;
}

/** Clamp */
export function clamp(v: number, lo: number, hi: number): number {
  return Math.max(lo, Math.min(hi, v));
}

/** Animate a numeric value with requestAnimationFrame
 *  Returns a cancel function.
 */
export function animateValue(
  from: number,
  to: number,
  duration: number,
  easing: (t: number) => number,
  onUpdate: (v: number) => void,
  onDone?: () => void,
): () => void {
  let start: number | null = null;
  let raf: number;

  function step(ts: number) {
    if (start === null) start = ts;
    const elapsed = ts - start;
    const t = clamp(elapsed / duration, 0, 1);
    onUpdate(lerp(from, to, easing(t)));
    if (t < 1) {
      raf = requestAnimationFrame(step);
    } else {
      onDone?.();
    }
  }

  raf = requestAnimationFrame(step);
  return () => cancelAnimationFrame(raf);
}
