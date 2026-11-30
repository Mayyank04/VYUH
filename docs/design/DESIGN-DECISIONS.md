# VYUH — Design Decisions & Architectural Rationale

**Date:** 2026-11-30  
**Status:** Approved  
**Platform:** VYUH (Unified Digital Threat Intelligence & Protection Platform)  
**Tagline:** *See the threat. Connect the evidence. Protect the next victim.*  

---

## 1. Product Visual Identity & Design Direction

VYUH is an investigative, evidence-first cybersecurity command-center and threat intelligence platform. It serves security engineers, threat analysts, digital forensics investigators, and incident response teams.

### Core Character Attributes:
- **Evidence-First:** Every threat score, correlation, or campaign attribution is backed by verifiable cryptographic artifacts and observable IOCs (Indicators of Compromise).
- **Calm & High-Precision:** No frantic flashing lights, no sci-fi neon animations, no faux terminal matrices. High-density, high-legibility telemetry that reduces cognitive fatigue during critical incident response.
- **Explainable & Trustworthy:** No "black box AI" claims. Machine learning confidence scores are paired with feature attribution and explainability rationale.
- **Privacy-Conscious & Local-First:** Designed with strict boundary controls, zero unprompted outbound telemetry, and local-first data integrity.

---

## 2. Color System Decisions

### Visual Direction: Deep Maritime Navy (Not Pure Black, Not Violet)
- **Problem with Pure Black (`#000000`):** Creates extreme harsh contrast against white text that strains eyes over 8-hour investigation shifts, and is the default marker of low-effort AI "dark mode" templates.
- **Problem with Purple/Violet Gradients:** Belongs to consumer web3 / generative AI hype sites; completely lacks credibility in professional SecOps environments.
- **The Solution:** A calibrated, deep maritime navy palette built around `#080c14`.

### Semantic Palette Hierarchy:
1. **Background Foundations:**
   - Base Canvas: `#080c14` (Deep midnight navy)
   - Elevated Background: `#0d131f` (Sidebars, command bars)
   - Surface Panels: `#121a29` (Investigation cards, data tables)
   - Surface Hover/Selected: `#182338` (Active table rows, focused items)
   - Hairline Borders: `#1f2d42` (Subtle 1px boundary)
   - Active/Focus Borders: `#0ea5e9` (High-visibility focus ring)

2. **Typography Contrast (WCAG 2.1 AA Compliant):**
   - Primary Text: `#f1f5f9` (Slate-100, contrast ratio > 14:1 against `#080c14`)
   - Secondary Text: `#94a3b8` (Slate-400, contrast ratio > 6.5:1)
   - Muted/Telemetry Text: `#64748b` (Slate-500, contrast ratio > 4.5:1)

3. **Deterministic Severity Colors (Never Rely on Color Alone):**
   - **Critical:** `#ef4444` (Red-500) | Surface: `#450a0a` | Border: `#7f1d1d` | Label: `[CRITICAL]`
   - **High:** `#f97316` (Orange-500) | Surface: `#431407` | Border: `#7c2d12` | Label: `[HIGH]`
   - **Medium:** `#eab308` (Yellow-500) | Surface: `#422006` | Border: `#713f12` | Label: `[MEDIUM]`
   - **Low:** `#06b6d4` (Cyan-500) | Surface: `#083344` | Border: `#164e63` | Label: `[LOW]`
   - **Info:** `#64748b` (Slate-500) | Surface: `#0f172a` | Border: `#1e293b` | Label: `[INFO]`
   - **Verified Evidence:** `#10b981` (Emerald-500) | Surface: `#022c22` | Border: `#064e3b` | Label: `VERIFIED ✓`
   - **Unverified Evidence:** `#f59e0b` (Amber-500) | Surface: `#451a03` | Border: `#78350f` | Label: `UNVERIFIED ⚠`

---

## 3. Typography Decisions

### 1. Primary Interface Face: `Inter` (Fallback: `system-ui, -apple-system, sans-serif`)
- **Reason:** Clean, neutral, exceptional legibility at small sizes (11px-13px data density), with tabular figures (`tnum`) support for numeric alignment in telemetry tables.

### 2. Monospace & Forensics Face: `JetBrains Mono` (Fallback: `ui-monospace, SFMono-Regular, monospace`)
- **Reason:** Designed specifically for code and forensic inspection. Has distinct glyphs for `0` vs `O`, `1` vs `l`, and clear punctuation. Used for SHA-256 hashes, IP addresses, CIDR blocks, YARA rules, and CVE numbers.

### Typographic Hierarchy:
- **Page Title / Hero:** `24px` to `28px` (Font weight 600, tracking `-0.02em`).
  *Decision:* Explicitly rejected 72px oversized AI hero typography. A cybersecurity command center does not waste viewport height on giant marketing slogans.
- **Section Heading:** `16px` to `18px` (Font weight 600, tracking `-0.01em`).
- **Body / Content:** `13px` to `14px` (Font weight 400, line height 1.5).
- **Dense Telemetry / Table Cell:** `12px` to `13px` (Font weight 400, tabular figures).
- **Metadata / Badges / Labels:** `10px` to `11px` (Font weight 600, uppercase with `0.05em` tracking).

---

## 4. Layout Architecture Decisions

1. **One Section Per Screen / Viewport Efficiency:**
   - Command center operators need situational awareness. Every primary workspace (Graph, Scanner, Evidence Vault, Response Desk) is designed to fit the viewport without mandatory infinite scroll.
2. **Investigation Split Panels:**
   - Left pane: Hierarchical list or queue (incidents, artifacts, IOCs).
   - Center pane: Visual canvas, graph, or evidence timeline.
   - Right drawer: Deep metadata inspection, cryptographic hash verification, raw JSON telemetry.
3. **No Arbitrary Card Grids:**
   - Information is structured using dense, sortable data tables with sticky headers, timeline trees, and graph nodes rather than identical cards.

---

## 5. Component Interaction & Tactile States

Every interactive component must provide deterministic tactile feedback across all 5 states:
1. **Default:** Crisp hairline border (`#1f2d42`), high contrast text.
2. **Hover:** Subtle surface elevation change (`#182338`), sharp border brightness increment (`#2b3e5b`).
3. **Active/Pressed:** Scaled-down tactile feedback (`transform: scale(0.98)` or inset shadow).
4. **Focus-Visible:** 2px high-visibility cyan focus ring (`#0ea5e9`) with 2px offset (`#080c14`). Accessible keyboard navigation.
5. **Disabled:** Reduced opacity (0.4), `cursor: not-allowed`, no hover elevation.
6. **Loading:** Inline spinner with accessible `aria-busy="true"` and `aria-live="polite"` status message.

---

## 6. Reference Systems & Provenance (Awesome Design MD Analysis)

The design system draws direct structural lessons from the 84 production design systems in `awesome-design-md`:
- **Linear (`linear.app`):**
  *Adopted:* Hairline borders (`1px solid #1f2d42`), measured negative letter-tracking, software-craft restraint, dense keyboard navigation.
  *Diverged:* Replaced Linear's consumer lavender (`#5e6ad2`) with cybersecurity telemetry cyan (`#0ea5e9`) and explicit high-contrast severity tiers.
- **ClickHouse (`clickhouse`):**
  *Adopted:* Unapologetic data-density, tabular figures, and embedding raw query output and telemetry directly in dark surfaces without decorative chrome.
- **Supabase (`supabase`):**
  *Adopted:* Clean monochrome surfaces with single-accent focus, structured drawer inspection models, and calm developer-first empty states.
- **Industrial SecOps (Crowdstrike Falcon / Palo Alto Cortex):**
  *Adopted:* Deterministic color-blind-safe severity badges, evidence chain verification, and actionable response triggers.

---

## 7. Decisions Intentionally Rejected

| Rejected Pattern | Reason for Rejection |
|------------------|----------------------|
| **Purple/Neon Glow Blobs** | Destroys credibility; looks like an AI crypto landing page rather than enterprise security infrastructure. |
| **Glassmorphism (`backdrop-blur-md bg-white/5`)** | Degrades text contrast over dark backgrounds; fails WCAG 2.1 AA accessibility standards. |
| **3-Card Bento Grids** | Forced layout pattern that does not reflect natural security data flows (tables, trees, graphs). |
| **Fake Counter Badges ("99.9% Safe")** | Fabricated metrics destroy user trust in forensic software. |
| **Floating Animated Elements** | Distracts operators during time-sensitive incident analysis; causes CPU/battery churn. |
| **Color-Only Severity Status** | Fails accessibility for color-blind analysts; all severity indicators require icon + text label. |
