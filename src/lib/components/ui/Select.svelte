<script lang="ts">
  interface Option { value: string | number; label: string }
  interface Props {
    options: Option[];
    value: string | number;
    label?: string;
    onchange?: (v: string | number) => void;
  }
  let { options, value = $bindable(), label, onchange }: Props = $props();

  function handleChange(e: Event) {
    const raw = (e.target as HTMLSelectElement).value;
    const opt = options.find(o => String(o.value) === raw);
    if (opt) {
      value = opt.value;
      onchange?.(opt.value);
    }
  }
</script>

<div class="select-wrap">
  {#if label}<span class="lbl">{label}</span>{/if}
  <div class="select-inner">
    <select value={String(value)} onchange={handleChange}>
      {#each options as opt}
        <option value={String(opt.value)}>{opt.label}</option>
      {/each}
    </select>
    <svg class="chevron" viewBox="0 0 12 8" width="10" height="7">
      <path d="M1 1l5 5 5-5" stroke="currentColor" stroke-width="1.5" fill="none" stroke-linecap="round"/>
    </svg>
  </div>
</div>

<style>
  .select-wrap {
    display: flex;
    align-items: center;
    gap: 8px;
  }

  .lbl {
    font-size: 12px;
    color: var(--text-muted);
    white-space: nowrap;
  }

  .select-inner {
    position: relative;
    display: flex;
    align-items: center;
  }

  select {
    appearance: none;
    background: var(--bg-tertiary);
    border: 1px solid var(--border);
    border-radius: 6px;
    color: var(--text-primary);
    font-size: 13px;
    font-weight: 500;
    padding: 6px 32px 6px 12px;
    cursor: pointer;
    transition: border-color var(--transition-fast), background var(--transition-fast);
    outline: none;
  }

  select:hover {
    border-color: var(--border-hover);
    background: var(--bg-secondary);
  }

  select:focus {
    border-color: var(--accent);
  }

  select option {
    background: var(--bg-secondary);
    color: var(--text-primary);
  }

  .chevron {
    position: absolute;
    right: 10px;
    pointer-events: none;
    color: var(--text-muted);
  }
</style>
