# G45 Healthcare Access Intelligence — Implementation Plan

## Scope and approach

Build a managed, multi-page React + TypeScript + Vite frontend for G45, a research-driven healthcare access intelligence platform. The workspace is newly initialized and contains no existing backend or `docs/API_CONTRACT.md`; the frontend will therefore use a typed API adapter pointed at `VITE_API_BASE_URL` (defaulting to `http://127.0.0.1:8000`) and must render honest loading, unavailable, empty, and error states when the FastAPI service is absent. No predictions, district statistics, feature importance, or research metrics will be fabricated.

The product will separate the ordinary-user workflow from research and administration. Home is prediction-first and plain-language; Clusters, Geography, Interventions, Model Insights, Research, and Overview hold the analytical detail. The prediction UI is fully structured and reviewable, but its submit action remains disabled with a visible integration notice until a real inference contract is connected. The adapter includes the documented endpoint families when available and preserves response integrity through runtime shape checks.

## Project structure

- `src/app/` — router, app shell, route metadata, and global providers.
- `src/pages/` — Home, Clusters, Geography, Interventions, ModelInsights, Research, and Overview route views.
- `src/components/` — navigation, layout, prediction workflow, charts, metric cards, empty/error states, and reusable UI.
- `src/services/api/` — typed API client, endpoint definitions, normalization, and integration-status helpers.
- `src/hooks/` — reduced-motion, API query, and scroll/interaction hooks.
- `src/animations/` — restrained motion primitives and page/section reveal helpers.
- `src/types/` — research, dashboard, cluster, geography, report, intervention, and prediction contracts.
- `src/styles/` — tokens, typography, global CSS, grain, and responsive foundations.
- `public/manus-routes.json` — complete route manifest for the seven-page application.

## Design system and visual direction

### Considered styles

- 0.06 — Swiss editorial intelligence: rigorous type, monochrome surfaces, and functional data rhythm.
- 0.08 — Biophilic clinical calm: soft daylight gradients and organic healthcare metaphors.
- 0.86 — Nocturne signal atlas: cinematic dark surfaces, orange signal lines, and asymmetric analytical storytelling.

### Selected direction: Nocturne signal atlas

**Design Movement:** A restrained fusion of premium launch-film minimalism and editorial data-atlas interfaces, designed for high-trust healthcare research rather than a generic dashboard.

**Core Principles:** Make classification feel simple; make evidence feel inspectable; use negative space as hierarchy; treat orange as a signal, never as decoration.

**Color Philosophy:** Near-black surfaces reduce visual noise and let research evidence carry the page. Warm off-white text keeps the product human. Signal orange is reserved for actions, selected states, and important analytical emphasis so users learn to read it as “attention / next step.”

**Layout Paradigm:** Asymmetric bento sections, split hero compositions, editorial one-column introductions, and master-detail analysis panels instead of repetitive centered dashboards.

**Signature Elements:** A fine-line orange “signal path” motif; faint contour/noise fields behind hero and section headers; compact mono labels and numeric readouts that feel like field notes.

**Interaction Philosophy:** Interactions should explain state changes. Hover states reveal meaning, filters update context, and unavailable data is framed as a research boundary rather than an error wall. No interaction should hide the source or caveat of a number.

**Animation:** Use CSS and Motion for short page and card transitions, with the system respecting `prefers-reduced-motion`. Favor 180–500ms opacity/translate/line-draw transitions, slow ambient signal movement in the hero, and animated counters only for real data. Avoid scroll-jacking, bouncing, and decorative motion that competes with reading.

**Typography System:** Geist for interface copy and display type; Geist Mono for labels, values, dates, and technical metadata. Display headings are compact, tight, and editorial. Body copy stays at comfortable reading sizes with relaxed line height.

**Brand Essence:** G45 turns complex household-level healthcare access evidence into clear barrier profiles and responsible planning insight. Personality: precise, grounded, humane.

**Brand Voice:** Headlines are direct and quietly confident; supporting copy names what the system can and cannot know. Example lines: “Understand the barriers. Improve access to care.” and “A clearer read on what stands between households and care.”

**Wordmark & Logo:** A compact `G45` wordmark paired with a three-segment signal notch: a geometric G-shape interrupted by an orange path mark, used as a small brand stamp in the navigation and footer.

**Signature Brand Color:** `#ff5a1f` signal orange.

## Pages and behavior

1. `/` — Home: hero, signal network visual, prediction workspace with guided inputs, review step, unavailable inference state, and links into insights.
2. `/clusters` — Cluster Analysis: three provisional profiles with real-reference counts and prevalence, explanatory copy, conditional chart placeholders that bind to API data when present, and analytical-population caveat.
3. `/geography` — Geographic Insights: data coverage status, available district statistics from API, and an explicit no-map state when district data is unavailable; never decorative fake geography.
4. `/interventions` — Intervention Planning: planning suggestions for the three profiles, supporting observed indicators, rationale, and limitations; recommendations are explicitly not causal claims.
5. `/model-insights` — Model Insights: methodology, evaluation metrics from the brief, validation status, and expandable technical explanations. Metrics are labelled reference findings and the page states that external validation is outstanding.
6. `/research` — Data & Research: NSS 80th Round context, analytical cohort, eligibility, data quality, limitations, phase documentation, and report browser with empty/download states.
7. `/overview` — Dashboard Overview: concise cohort, pipeline, experiment, and validation status cards with live API loading/error states.

## Backend contract handling

The API client will attempt to read the documented endpoint families: `/api/health`, `/api/dashboard/summary`, `/api/datasets`, `/api/pipeline/runs`, `/api/experiments`, `/api/clusters`, `/api/evaluation`, `/api/districts`, `/api/interventions`, and `/api/reports`. Because the actual OpenAPI contract is not present in this workspace, the client will not assume response fields beyond defensive normalization. Prediction requests will not be sent: the UI documents the exact missing capability and exposes a disabled submit state until a supported inference endpoint is supplied.

## Tooling and delivery

Use Vite, React, TypeScript, Tailwind CSS, Motion for React, Lucide icons, and Recharts. Configure the managed runtime for the Vite dev server on port 3000, add the route manifest before startup, enable host-managed TypeScript diagnostics, run typecheck and production build, and save the finished website as a checkpoint on `origin/main`.
