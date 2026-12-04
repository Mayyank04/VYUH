# VYUH DESIGN SYSTEM (DESIGN.md)

**Product:** VYUH (Unified Digital Threat Intelligence & Protection Platform)  
**Tagline:** *See the threat. Connect the evidence. Protect the next victim.*  
**Version:** 1.1.0 (Phase 12 Product Transformation)  
**Standard:** Antigravity Global Frontend Design Quality Standard  

---

## 1. Product Identity & Design Principles

VYUH is a high-precision, evidence-first digital threat intelligence and cybersecurity investigation platform. It provides security analysts and digital forensics teams with deep situational awareness, cryptographic evidence verification, and threat actor network correlation.

### Core Design Principles:
1. **Evidence-First Over Decoration:** Every visual element must convey authentic operational telemetry or provide functional interaction. Decorative filler, fake charts, and ornamental animations are strictly forbidden.
2. **Calm Precision:** Incident response environments are high-stress. Interfaces must use restrained maritime dark navy foundations, razor-sharp hairline borders, and predictable layout grids to minimize cognitive load.
3. **High Data Density Without Clutter:** Display complex IOCs, IP addresses, CVEs, and cryptographic hashes cleanly using tabular typography (`JetBrains Mono`) and structured data tables.
4. **Explainable Telemetry:** Machine learning scores and threat assessments must always present verifiable feature contributions and evidence provenance.
5. **Universal Accessibility:** High-contrast text (> 7:1 for body copy), strict WCAG 2.1 AA compliance, and zero reliance on color alone for critical status indicators.

---

## 2. Color Tokens

The VYUH color palette is grounded in a deep maritime command-center navy. It intentionally rejects pure black (`#000000`) and purple/neon gradients.

### 2.1 Foundation Surfaces
```css
:root {
  /* Canvas & Elevated Backgrounds */
  --vyuh-canvas: #080c14;          /* Base background */
  --vyuh-elevated: #0d131f;        /* Sidebars, header bars, modals */
  --vyuh-surface: #121a29;         /* Workspace panels, cards, data rows */
  --vyuh-surface-hover: #182338;   /* Interactive hover, active row */
  --vyuh-surface-active: #1e2c45;  /* Pressed state, selected item */

  /* Hairline Borders */
  --vyuh-border-subtle: #192333;   /* Dividers, inner gridlines */
  --vyuh-border-hairline: #1f2d42; /* Standard card/panel border */
  --vyuh-border-strong: #2b3e5b;   /* Hovered card border, active input border */
  --vyuh-border-focus: #0ea5e9;    /* Focus ring (telemetry cyan) */

  /* Typography / Ink */
  --vyuh-text-primary: #f1f5f9;    /* High-contrast headings and body (Slate-100) */
  --vyuh-text-secondary: #94a3b8;  /* Labels, table headers, descriptions (Slate-400) */
  --vyuh-text-muted: #64748b;      /* Timestamps, metadata, inactive states (Slate-500) */
  --vyuh-text-code: #38bdf8;       /* Hashes, IPs, CVE tags (Cyan-400) */

  /* Chromatic Accents */
  --vyuh-accent-primary: #0ea5e9;  /* Telemetry Cyan (Sky-500) */
  --vyuh-accent-hover: #38bdf8;    /* Lighter Cyan (Sky-400) */
  --vyuh-accent-active: #0284c7;   /* Deep Cyan (Sky-600) */
  --vyuh-accent-glow: rgba(14, 165, 233, 0.15); /* Controlled focus indicator */
}
```

### 2.2 Semantic Severity Tokens
Severity indicators require 3 mandatory properties: Background Surface, Hairline Border, and Accessible Foreground Text.

| Severity Tier | Text / Icon | Surface Tint | Border Stroke | Badge Label |
|---------------|-------------|--------------|---------------|-------------|
| **Critical**  | `#ef4444` (Red-500) | `#450a0a` (Red-950) | `#7f1d1d` (Red-900) | `[CRITICAL]` |
| **High**      | `#f97316` (Orange-500) | `#431407` (Orange-950) | `#7c2d12` (Orange-900) | `[HIGH]` |
| **Medium**    | `#eab308` (Yellow-500) | `#422006` (Yellow-950) | `#713f12` (Yellow-900) | `[MEDIUM]` |
| **Low**       | `#06b6d4` (Cyan-500) | `#083344` (Cyan-950) | `#164e63` (Cyan-900) | `[LOW]` |
| **Info**      | `#64748b` (Slate-500) | `#0f172a` (Slate-950) | `#1e293b` (Slate-800) | `[INFO]` |

### 2.3 Cryptographic Integrity Tokens
| State | Text / Icon | Surface Tint | Border Stroke | Requirement |
|-------|-------------|--------------|---------------|-------------|
| **Verified** | `#10b981` (Emerald-500) | `#022c22` | `#064e3b` | Must include `✓` check icon + `VERIFIED` label |
| **Unverified** | `#f59e0b` (Amber-500) | `#451a03` | `#78350f` | Must include `⚠` alert icon + `UNVERIFIED` label |
| **Compromised** | `#ef4444` (Red-500) | `#450a0a` | `#7f1d1d` | Must include `✕` cross icon + `COMPROMISED` label |

---

## 3. Typography Hierarchy

### 3.1 Font Stacks
- **UI & Content:** `Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif`
- **Telemetry & Forensics:** `"JetBrains Mono", "SF Mono", Menlo, Consolas, monospace`

### 3.2 Scale & Roles
```css
/* Typography Scale */
--text-hero: 24px;       /* Line height: 32px, Weight: 600, Letter spacing: -0.02em */
--text-title: 18px;      /* Line height: 26px, Weight: 600, Letter spacing: -0.01em */
--text-section: 15px;    /* Line height: 22px, Weight: 600, Letter spacing: -0.005em */
--text-body: 13px;       /* Line height: 20px, Weight: 400, Letter spacing: normal */
--text-telemetry: 12px;  /* Line height: 18px, Weight: 400, Tabular figures enabled */
--text-caption: 11px;    /* Line height: 16px, Weight: 500, Letter spacing: 0.02em */
--text-badge: 10px;      /* Line height: 14px, Weight: 700, Letter spacing: 0.05em, Uppercase */
```

---

## 4. Spacing & Spatial Rhythm

VYUH adheres to a strict 4px/8px modular scale. Spacing between related telemetry components must remain tight and deliberate.

- `space-1`: 4px (Inline icon gaps, badge internal padding)
- `space-2`: 8px (Small button padding, table row vertical padding)
- `space-3`: 12px (Compact form field gap, card header separation)
- `space-4`: 16px (Panel internal padding, standard element margin)
- `space-6`: 24px (Section separation, workspace gutter)
- `space-8`: 32px (Major view dividers)

**Equal Edges Rule:** Panels, tables, and inspection panes within the same workspace grid must maintain equal outer margins and consistent hairline borders.

---

## 5. Layout Architecture

1. **One Section Per Screen Discipline:** Primary investigation tools (Graph, Scanner, Evidence Ledger) occupy the full visible height (`h-screen` or `100dvh`), avoiding arbitrary page scrollbars.
2. **Three-Pane Investigation Workspace:**
   - **Left Navigation & Queue:** `280px` fixed width, collapsible.
   - **Center Canvas:** Flexible viewport for data tables, visual graph canvas, or incident analysis.
   - **Right Inspection Drawer:** `360px` to `420px` sliding panel for deep forensic drill-down.
3. **No Decorative Bento Grids:** Content dictates layout:
   - Incident lists -> Dense tabular grids with sortable columns.
   - Evidence files -> Cryptographic integrity ledger rows.
   - Threat relations -> Cytoscape.js interactive network canvas.

---

## 6. Component Rules & Tactile States

### 6.1 Buttons
- **Primary Action (Cyan Telemetry):**
  - Default: `bg-[#0ea5e9] text-[#080c14] font-semibold text-xs px-3 py-1.5 rounded-sm`
  - Hover: `bg-[#38bdf8]`
  - Active: `bg-[#0284c7] scale-[0.98]`
  - Focus-visible: `ring-2 ring-[#0ea5e9] ring-offset-2 ring-offset-[#080c14]`
  - Disabled: `opacity-40 cursor-not-allowed`
- **Secondary / Ghost (Command Center):**
  - Default: `bg-[#121a29] border border-[#1f2d42] text-[#f1f5f9] text-xs px-3 py-1.5 rounded-sm`
  - Hover: `bg-[#182338] border-[#2b3e5b]`
  - Active: `bg-[#1e2c45]`

### 6.2 Data Tables
- Sticky headers with subtle background (`#0d131f`) and 1px bottom border (`#1f2d42`).
- Row hover: `#182338`.
- Alternating subtle row backgrounds are forbidden; row borders (`#192333`) provide crisp separation.
- Numeric columns (Risk score, packet counts, bytes) must be right-aligned with `font-mono tabular-nums`.

### 6.3 Empty, Loading & Error States
- **Empty States:** Clear technical explanation of what data is expected, what command or action triggers population, and a functional CTA button. Never display a blank empty card.
- **Loading States:** Deterministic skeleton lines matching real text heights or an inline spinner with `aria-live="polite"`. No pulsating full-page glowing animations.
- **Error States:** Actionable message detailing error code, reason, and a "Retry" or "Inspect Diagnostics" button.

---

## 7. Data Visualization & Graph Standards

1. **ThreatGraph Canvas (Cytoscape.js):**
   - Background: Dark Navy Canvas (`#080c14`).
   - Node styling: Solid fills mapped to entity types (IP: Blue, Domain: Cyan, Malware Hash: Red, Actor: Purple).
   - Edges: Hairline slate (`#334155`), active traffic/correlation: Cyan (`#0ea5e9`).
   - Physics: Deterministic layout (dagre or cose-bilkent); no endless bouncy float animation.
2. **Telemetry Charts (Recharts):**
   - Gridlines: `#192333` (Subtle 1px dashed or solid).
   - Tooltips: Dense dark popover (`#0d131f` background, `#1f2d42` border, monospace values).

---

## 8. Interaction & Keyboard Accessibility

- **Keyboard First:** Every primary command is accessible via keyboard.
- `Cmd+K` or `Ctrl+K`: Global threat search & command palette.
- `J` / `K`: Incident queue navigation up/down.
- `Enter`: Open selected incident inspection drawer.
- `Esc`: Close drawer / modal.
- Tab navigation order is strictly preserved; focus rings are never removed with `outline: none` without providing an accessible `focus-visible` ring.

---

## 9. Accessibility (WCAG 2.1 AA)

1. Contrast ratio between `--vyuh-text-primary` (`#f1f5f9`) and `--vyuh-canvas` (`#080c14`) is **16.5:1** (exceeds WCAG AAA requirements).
2. Contrast ratio between `--vyuh-text-secondary` (`#94a3b8`) and `--vyuh-canvas` is **7.4:1** (exceeds WCAG AA requirements).
3. Non-color indicators: Every severity, verification, and alert state pairs color with an SVG icon and a text label.
4. Screen readers: ARIA live regions for streaming incident updates, proper `aria-expanded` attributes on collapsible panes, and descriptive labels on all icon-only buttons.

---

## 10. Prohibited AI-Slop Anti-Patterns

1. **NO Neon Glowing Orbs:** No `blur-3xl` radial gradients floating behind cards.
2. **NO Glassmorphism:** No translucent `backdrop-blur` stacked over busy gradients. Surfaces must be solid, high-contrast, opaque dark navy.
3. **NO Arbitrary 3-Card Bento Grids:** Scaffolding must match the operational task (split workspace, tables, graph).
4. **NO Fabricated Metrics:** No fake counters ("99.9% secured", "1M threats detected") unless bound to live backend telemetry.
5. **NO Dead Buttons:** Every button, tab, and toggle must be wired to an active handler or route.
6. **NO Generic AI Copy:** Prohibit vague marketing slogans ("Next-generation AI cyber shield"). Use precise, domain-accurate technical language.

---

## 11. Design Reference Provenance

This system is informed by analytical study of 4 reference designs from `awesome-design-md`:
- **Linear (`linear.app`):** Precision hairline borders, measured typography scale, keyboard-centric command architecture.
- **ClickHouse (`clickhouse`):** High-density telemetry formatting, unapologetic monospace data presentation.
- **Supabase (`supabase`):** Calm developer-first surfaces, focused single-accent visual discipline.
- **Enterprise SecOps:** Incident severity mapping, chain-of-custody cryptographic evidence standards.
