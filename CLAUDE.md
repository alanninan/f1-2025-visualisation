
## Design Context

**Personality**: Luxury Performance — restrained, geometric, deliberate. Ferrari press kit meets telemetry HUD.

**Fonts**: `--font-display: 'Barlow Condensed'` (900 weight for KPIs/headings), `--font-body: 'Plus Jakarta Sans'` (400/600 for body/labels). Never use DM Sans, IBM Plex Sans, Inter, or system fonts.

**Colors**: Near-black charcoal base (`#0b0b0d`). F1 red (`#e10600`) only where it earns its place — never decorative. Borders `rgba(255,255,255,0.07)`. See `src/app.css` for all tokens.

**Cards**: 4px radius, `var(--card-border)`, no box shadows.

**Rules**:
- KPI numbers: Barlow Condensed 900, 52px minimum — declare, don't suggest
- NO glassmorphism, NO gradients, NO rounded-rectangle-with-colored-border-on-one-side
- NO accent bars on cards — use accent color on the value text itself
- Chart chrome (grid lines, axes) should nearly disappear; data is the hero
- Motion only for state transitions, never decorative
