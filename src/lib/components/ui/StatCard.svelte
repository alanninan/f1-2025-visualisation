<script lang="ts">
  interface Props {
    label: string;
    value: string;
    sub?: string;
    accent?: string;
  }
  let { label, value, sub, accent }: Props = $props();
</script>

<div class="stat">
  <p class="label">{label}</p>
  <p class="value tabular" style={accent ? `color:${accent}` : ''}>{value}</p>
  {#if sub}<p class="sub">{sub}</p>{/if}
</div>

<style>
  /* Open editorial stat — no card box, just text + bottom rule */
  .stat {
    padding: 20px 0 18px;
    border-bottom: 1px solid var(--border);
  }

  .label {
    font-family: var(--font-body);
    font-size: 9px;
    font-weight: 700;
    color: var(--text-muted);
    text-transform: uppercase;
    letter-spacing: 0.14em;
    margin-bottom: 8px;
  }

  .value {
    font-family: var(--font-display);
    font-size: 52px;
    font-weight: 900;
    color: var(--text-primary);
    letter-spacing: -0.02em;
    line-height: 1;
  }

  .sub {
    font-family: var(--font-body);
    font-size: 11px;
    color: var(--text-muted);
    margin-top: 7px;
    letter-spacing: 0.01em;
  }
</style>
