/**
 * Svelte action: animates a number element from 0 to `to` on mount,
 * and re-animates when the value changes.
 */
export function countUp(node: HTMLElement, to: number) {
  let raf: number;
  let startTime: number | null = null;
  const duration = 700; // ms

  function easeOutQuart(t: number): number {
    return 1 - Math.pow(1 - t, 4);
  }

  function run(target: number) {
    cancelAnimationFrame(raf);
    startTime = null;

    function frame(ts: number) {
      if (!startTime) startTime = ts;
      const elapsed = ts - startTime;
      const progress = Math.min(elapsed / duration, 1);
      const value = Math.round(easeOutQuart(progress) * target);
      node.textContent = String(value);
      if (progress < 1) raf = requestAnimationFrame(frame);
    }

    raf = requestAnimationFrame(frame);
  }

  run(to);

  return {
    update(newTo: number) {
      run(newTo);
    },
    destroy() {
      cancelAnimationFrame(raf);
    },
  };
}
