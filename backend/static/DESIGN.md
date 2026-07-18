---
name: Synthetic Intelligence Interface
colors:
  surface: '#131315'
  surface-dim: '#131315'
  surface-bright: '#39393b'
  surface-container-lowest: '#0e0e10'
  surface-container-low: '#1c1b1d'
  surface-container: '#201f22'
  surface-container-high: '#2a2a2c'
  surface-container-highest: '#353437'
  on-surface: '#e5e1e4'
  on-surface-variant: '#c2c6d6'
  inverse-surface: '#e5e1e4'
  inverse-on-surface: '#313032'
  outline: '#8c909f'
  outline-variant: '#424754'
  surface-tint: '#adc6ff'
  primary: '#adc6ff'
  on-primary: '#002e6a'
  primary-container: '#4d8eff'
  on-primary-container: '#00285d'
  inverse-primary: '#005ac2'
  secondary: '#ddb7ff'
  on-secondary: '#490080'
  secondary-container: '#6f00be'
  on-secondary-container: '#d6a9ff'
  tertiary: '#c8c6c9'
  on-tertiary: '#303033'
  tertiary-container: '#919094'
  on-tertiary-container: '#29292c'
  error: '#ffb4ab'
  on-error: '#690005'
  error-container: '#93000a'
  on-error-container: '#ffdad6'
  primary-fixed: '#d8e2ff'
  primary-fixed-dim: '#adc6ff'
  on-primary-fixed: '#001a42'
  on-primary-fixed-variant: '#004395'
  secondary-fixed: '#f0dbff'
  secondary-fixed-dim: '#ddb7ff'
  on-secondary-fixed: '#2c0051'
  on-secondary-fixed-variant: '#6900b3'
  tertiary-fixed: '#e4e1e5'
  tertiary-fixed-dim: '#c8c6c9'
  on-tertiary-fixed: '#1b1b1e'
  on-tertiary-fixed-variant: '#47464a'
  background: '#131315'
  on-background: '#e5e1e4'
  surface-variant: '#353437'
typography:
  headline-lg:
    fontFamily: Inter
    fontSize: 32px
    fontWeight: '600'
    lineHeight: 40px
    letterSpacing: -0.02em
  headline-md:
    fontFamily: Inter
    fontSize: 24px
    fontWeight: '600'
    lineHeight: 32px
    letterSpacing: -0.01em
  body-base:
    fontFamily: Inter
    fontSize: 14px
    fontWeight: '400'
    lineHeight: 20px
  body-sm:
    fontFamily: Inter
    fontSize: 12px
    fontWeight: '400'
    lineHeight: 16px
  label-caps:
    fontFamily: Geist
    fontSize: 11px
    fontWeight: '600'
    lineHeight: 12px
    letterSpacing: 0.05em
  mono-data:
    fontFamily: JetBrains Mono
    fontSize: 13px
    fontWeight: '400'
    lineHeight: 18px
  mono-label:
    fontFamily: JetBrains Mono
    fontSize: 11px
    fontWeight: '500'
    lineHeight: 14px
rounded:
  sm: 0.125rem
  DEFAULT: 0.25rem
  md: 0.375rem
  lg: 0.5rem
  xl: 0.75rem
  full: 9999px
spacing:
  sidebar_width: 240px
  evidence_panel_width: 360px
  gutter: 1rem
  container_padding: 1.5rem
  stack_gap_sm: 0.5rem
  stack_gap_md: 1rem
---

## Brand & Style

The design system is engineered for high-performance AI analytics, targeting data scientists and engineers who require high information density without cognitive overload. The aesthetic is **High-Contrast Modern / Minimalist**, drawing heavy inspiration from developer-centric tools. It prioritizes clarity, precision, and "technical truth."

The atmosphere is "Dark-Room Command Center"—a deep charcoal environment that recedes to allow vibrant, neon-accented data points and AI-generated insights to pop. It utilizes crisp, high-contrast typography and subtle glassmorphism to create a sense of depth and sophisticated technical layers.

## Colors

The palette is built on a "Total Dark" foundation. 
- **Core Backgrounds:** Use `#09090b` for the main canvas and `#18181b` for elevated surfaces and cards.
- **Accents:** Electric Blue (`#3b82f6`) is reserved for primary actions and active states. Neon Purple (`#a855f7`) specifically denotes AI-generated content, suggestions, or automated insights.
- **Status:** High-saturation Green and Orange are used sparingly for critical status indicators (e.g., model health, data drift).
- **Borders:** Use `#27272a` for all structural dividers to maintain a low-profile, "stealth" UI.

## Typography

This design system uses a dual-type approach:
- **Inter:** The primary workhorse for the UI. It provides high legibility at small scales in a dense interface. Headlines are tight and semi-bold.
- **JetBrains Mono:** Used for all technical data, model IDs (e.g., `Llama-3-70B`), logs, and raw review data. This distinguishes "The System" from "The Data."
- **Geist:** Used for secondary labels and navigation elements to provide a sharp, contemporary developer aesthetic.

## Layout & Spacing

The layout follows a **Strict 3-Column Fixed-Grid** model to maximize efficiency:
1.  **Left Sidebar (240px):** Navigation and workspace switching. Fixed position.
2.  **Main Workspace (Fluid):** The central hub for analysis, charts, and primary data tables.
3.  **Right Evidence Panel (360px):** Contextual raw data, "receipt-style" cards, and metadata.

**Spacing Rhythm:**
A tight 4px baseline grid is used. Information density is high, so padding within cards should be compact (12px - 16px). Margin between panels is exactly 1px (using border color `#27272a`) or 16px depending on the layout mode.

## Elevation & Depth

Depth is conveyed through **Tonal Layers** and **Glassmorphism**, rather than traditional shadows.
- **Base Level (0):** `#09090b` (Main background).
- **Surface Level (1):** `#18181b` (Sidebar, cards, panels).
- **Overlays (2):** `rgba(24, 24, 27, 0.8)` with a `20px` backdrop-blur. Used for dropdowns, modals, and tooltips.
- **Borders:** Subtle 1px solid borders (`#27272a`) define all containers. Do not use ambient shadows; the contrast between charcoal and black handles all necessary separation.

## Shapes

The design system uses a **Soft (0.25rem)** roundedness profile to maintain a precise, engineered look. 
- Standard components (buttons, inputs) use a 4px radius.
- Large containers and cards use an 8px (`rounded-lg`) radius.
- "Receipt-style" cards in the evidence panel use 0px radius on the top/bottom edges when stacked to create a continuous "ledger" feel.

## Components

### Buttons
- **Primary:** Background `#3b82f6`, text white, 4px radius. 
- **AI-Action:** Background `#a855f7`, text white.
- **Ghost:** Border `1px solid #27272a`, background transparent, hover background `#18181b`.

### Receipt Cards
Used in the Right Evidence Panel for raw reviews. Features a mono-spaced header, a 1px dashed divider, and mono-spaced body text. Background is slightly darker than the panel surface.

### Input Fields
Dark backgrounds (`#09090b`) with a 1px border (`#27272a`). Focus state uses a 1px Electric Blue ring with no glow.

### Status Indicators
Small 6px solid circles. Use Success Green for healthy models and Warning Orange for anomalies.

### Chips/Tags
Small, low-profile badges using `mono-label` typography. Backgrounds are semi-transparent versions of the accent colors (e.g., `rgba(59, 130, 246, 0.1)`).