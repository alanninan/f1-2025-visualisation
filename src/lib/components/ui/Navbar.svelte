<script lang="ts">
  import { page } from '$app/stores';

  const links = [
    { href: '/',             label: 'Overview' },
    { href: '/drivers',      label: 'Drivers' },
    { href: '/teams',        label: 'Teams' },
    { href: '/races',        label: 'Races' },
    { href: '/compare',      label: 'Compare' },
  ];

  function isActive(href: string): boolean {
    if (href === '/') return $page.url.pathname === '/';
    return $page.url.pathname.startsWith(href);
  }
</script>

<nav>
  <div class="inner">
    <a class="wordmark" href="/">
      <span class="mark">F1</span><span class="sep">·</span><span class="season">2025</span>
    </a>

    <div class="links">
      {#each links as link}
        <a href={link.href} class:active={isActive(link.href)}>{link.label}</a>
      {/each}
    </div>
  </div>
</nav>

<style>
  nav {
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    z-index: 100;
    height: 50px;
    background: var(--bg-primary);
    border-bottom: 2px solid var(--accent);
  }

  .inner {
    max-width: 1440px;
    margin: 0 auto;
    height: 100%;
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 0 40px;
  }

  .wordmark {
    font-family: var(--font-display);
    font-weight: 900;
    font-size: 20px;
    letter-spacing: -0.02em;
    display: flex;
    align-items: baseline;
  }

  .mark   { color: var(--accent); }
  .sep    { color: var(--border-hover); margin: 0 2px; font-weight: 400; }
  .season { color: var(--text-secondary); font-weight: 600; font-size: 15px; }

  .links {
    display: flex;
    align-items: center;
  }

  .links a {
    font-family: var(--font-body);
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: var(--text-muted);
    padding: 6px 14px;
    transition: color var(--transition-fast);
  }

  .links a:hover  { color: var(--text-secondary); }
  .links a.active { color: var(--text-primary); }
</style>
