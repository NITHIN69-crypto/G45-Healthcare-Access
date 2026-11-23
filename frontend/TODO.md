# G45 Delivery TODO

> Integration status: the frontend is wired to the documented FastAPI routes and passes TypeScript and production-build validation. The backend cannot currently be reached because the supplied repository is missing `artifacts/phase2b/lca_k3_assignments.csv.gz`; no research values were generated or substituted. Household inference remains intentionally disabled because the backend exposes no prediction endpoint.

## Outcome 1 — Premium multi-page G45 application shell
- [x] Build all seven routes: `/`, `/clusters`, `/geography`, `/interventions`, `/model-insights`, `/research`, and `/overview`.
- [x] Use React, TypeScript, Vite, Motion for React, Recharts or an equivalent charting library, and Lucide icons.
- [x] Maintain reusable separation across pages, layouts, components, services, hooks, animations, types, and styles.
- [x] Apply the locked dark visual system: `#0b0b0c` main background, `#111113` secondary background, `#17171a` elevated surfaces, warm off-white text, and exactly one strong accent `#ff5a1f`.
- [x] Use Geist and Geist Mono (or robust local/system fallbacks) with editorial headings, compact line heights, generous spacing, 20px-radius cards, thin borders, pills, and responsive layouts.
- [x] Keep the brand identity intelligent, trustworthy, research-driven, modern, premium, and human-centred; avoid generic medical cross logos, excessive medical imagery, and hospital-management styling.

## Outcome 2 — Home prediction-first experience
- [x] Make the homepage simple, elegant, and focused, with headline “Understand the barriers. Improve access to care.” and supporting copy “An intelligent research platform that identifies patterns of healthcare access barriers among rural households.”
- [x] Provide “Analyze a Household” and “Explore Insights” actions and a restrained abstract access-network visual rather than stock healthcare photography.
- [x] Provide a guided household analysis interface with clear sections, helpful explanations, validation, missing-value handling, errors, and a review-before-submit step.
- [x] Do not invent feature names or substitute demographic inputs for model inputs; do not interpret blank responses as absence of barriers; do not classify households outside supported eligibility conditions.
- [x] If no supported prediction endpoint exists, keep submission disabled, identify the integration gap, document the required contract, and do not simulate model predictions.
- [ ] When a genuine prediction response becomes available, reserve the result experience for actual class, posterior membership probability, supported indicators, observed patterns, evidence-linked recommendations, and limitations; never call posterior membership probability a future-problem probability and never invent feature importance or causal explanations.

## Outcome 3 — Research and analytical pages
- [ ] Display the three provisional profiles accurately: Long-wait-predominant (427 households), Diffuse multi-reason pattern (2,105 households), and Quality/doctor-unavailability-predominant (1,192 households).
- [ ] Explain that prevalences describe the eligible analytical population: 3,724 households, with 11.5%/13.0%, 56.5%/57.5%, and 32.0%/29.5% unweighted/weighted prevalence respectively.
- [ ] Show cluster charts, distributions, comparisons, weighted/unweighted prevalence, and backend-driven conditional response probabilities when actual data is available; otherwise show honest unavailable states.
- [ ] Keep geographic analytics limited to actual API-provided district-level observations or properly aggregated statistics; do not fabricate distances, travel times, road accessibility, facility capacity, or fake facility locations.
- [ ] Translate observed patterns into clearly labelled planning suggestions with supporting indicators, rationale, and evidence limitations; never claim the model proves an intervention will work.
- [ ] Explain Latent Class Analysis, StepMix, three-class reference methodology, eligibility, BIC, relative entropy, PSU-held-out ARI, ARI SD, posterior certainty, weighted sensitivity, K-Means comparison, local-independence diagnostics, and convergence information in Model Insights, with accessible explanations and validation status.
- [ ] Clearly display: internal validation promising; external validation outstanding; residual local dependence identified; generalisability not yet established.
- [ ] Provide NSS 80th Round dataset information, cohort and eligibility, data quality, preprocessing, missingness, linkage diagnostics, Phase 0–3 documentation, searchable reports, and no raw household microdata.
- [ ] Keep Overview concise and distinct from Model Insights.

## Outcome 4 — Real backend integration and data integrity
- [x] Implement a reusable, strongly typed API client using the exact documented endpoint groups when available: `/api/health`, `/api/dashboard/summary`, `/api/datasets`, `/api/pipeline/runs`, `/api/experiments`, `/api/clusters`, `/api/evaluation`, `/api/districts`, `/api/interventions`, and `/api/reports`.
- [x] Inspect and use actual response schemas if the FastAPI contract is provided; otherwise expose the exact frontend integration gap rather than inventing endpoints or fields.
- [x] Include loading, empty, unavailable, and error states across API-driven pages.
- [x] Never fabricate cluster counts, evaluation scores, district statistics, predictions, confidence values, barrier distributions, or intervention effectiveness; separate any design-only demonstration content from live data.

## Outcome 5 — Navigation, motion, accessibility, and responsive quality
- [x] Use a sophisticated navigation with G45 mark, clear active states, prediction access from every page, hide-on-scroll behavior where appropriate, and an accessible mobile drawer.
- [x] Implement restrained page transitions, section reveals, signal-line/ambient hero motion, chart transitions, and result reveals without scroll-jacking or excessive animation.
- [x] Respect `prefers-reduced-motion` and provide functional non-animated alternatives.
- [x] Work on desktop, laptop, tablet, and mobile with keyboard-accessible controls and no form/route/scroll interference.

## Outcome 6 — Build, diagnostics, and delivery
- [x] Serve `public/manus-routes.json` with the complete route set before the dev server starts.
- [x] Configure host-managed TypeScript diagnostics and resolve actionable errors.
- [x] Verify navigation, routing, API integration wiring, form validation, unavailable prediction workflow, responsive behavior, reduced motion, loading states, browser console errors, and TypeScript/build output.
- [ ] Save a successful production build and checkpoint the complete application to `origin/main`.
