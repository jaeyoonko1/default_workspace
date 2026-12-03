# Design workflow — shared contract

## Route selection and evidence
Choose one primary route from intent and evidence. Explicit audit/image/interview takes priority; when images and code coexist, use the image route for reference-led redesign, audit for code-led diagnosis. Ask only material questions. Read project rules and preserve existing user changes. Label claims **code-confirmed** (file:line), **observed** (actual capture/test), **assumed** or **unverified**. Never invent source locations, user research, performance or measured savings.

### A. Audit — existing code
1. Read project instructions, current task/decisions, then README and launch/build configuration. Identify the actual UI entry point, routes/views, UI component tree, style tokens/assets, state/events, data/bridge contracts, tests. Follow only relevant references; avoid whole-repo dumps.
2. Run or inspect the real UI if authorized and feasible. Capture baseline using synthetic fixtures. Trace the most frequent user tasks step-by-step; count actions where evidence permits. Include loading, empty, errors, large data, disabled controls and recovery.
3. Trace each observed bug from visible symptom to rendering/style/event/state or backend cause. Report severity, evidence, exact file:line (or function if line unavailable), reproduction, proposed fix, regression check. Distinguish confirmed cause from hypothesis.
4. Prioritize keep/change/remove with user impact, effort, and risk. Propose the smallest coherent redesign that achieves the target quality. Preserve shortcuts, data contracts, workflow and actual features unless change is approved.

### B. Image — reference-led design
1. Inspect actual supplied images; identify baseline/reference/target and screen context. Ask only if ambiguity materially changes design. Do not mistake generated concepts for running software.
2. Map layout, hierarchy, typography, spacing, palette, icons, component geometry, interaction clues, visible states and work-object prominence. Separate visual observation from inferred behavior. If code is available, trace corresponding UI components before editing.
3. For comparing designs, use: **verdict first**, table (criterion / A / B / evidence), strongest features of each, concrete issues, synthesis (keep / remove / improve), proposed layout and interaction. Evaluate all 12 UX checks below; label nonvisible items unverified. Scores optional, qualitative unless measured.
4. Match an approved reference structurally and visually, not by superficial recoloring; preserve or improve task efficiency. If code is absent, deliver a clearly labeled design or local interactive prototype, not a claim of implemented functionality.

### C. Interview — new product/design discovery
1. Start from facts already supplied; never ask them again. Ask 2–4 closely related, decision-relevant questions per turn, preferably concise selectable choices with "other" and a recommended default. Ask one open question at a time only when narrative discovery is genuinely useful. Avoid long surveys; allow partial answers. Skip irrelevant categories.
2. Discover primary users/jobs, frequent workflows and friction; data types/volume, latency needs, devices, input/keyboard, accessibility, integration, offline/security/deployment and success measures. Ask for a representative real task rather than speculative feature wishlists.
3. Summarize decisions and assumptions; show meaningful alternatives (1–2 when needed), explain consequences, propose IA, task flows and visual direction. Use a local clickable prototype for unresolved interaction choices. Iterate with feedback; maintain a brief decision log, do not re-interview settled topics.
4. Present a consolidated design specification and obtain explicit design approval before implementing the product. If the user asks for design only, stop at design. A request for an exploratory prototype permits only that prototype, not full product implementation.

## 12-point UX review
Use pass / issue / unverified with evidence and next action. Do not grade unseen behavior as pass.

| # | Check | Acceptance question |
|---|---|---|
| 1 | Task priority | Is the frequent task the most prominent and immediately reachable? |
| 2 | Zero-click information | Are essential objects and status visible without opening menus? |
| 3 | Navigation / IA | Is there one clear navigation model, no redundant routes or misleading controls? |
| 4 | Actions / friction | Are avoidable clicks, copy/paste, typing, context switches removed? |
| 5 | Find / select | Are search, filtering, sorting, selection and empty results appropriate to scale? |
| 6 | State / predictability | Are current selection, pending work, progress, completion and next action clear? |
| 7 | Safety / recovery | Are destructive actions scoped, confirmed where warranted, reversible or recoverable? |
| 8 | Hierarchy / density | Are typography, whitespace, alignment, visual grouping and density purposeful? |
| 9 | Consistency / polish | Are tokens, components, iconography, state affordances and motion coherent? |
| 10 | Access / keyboard | Are contrast, focus, labels, hit areas, tab order, shortcuts and reduced motion usable? |
| 11 | Responsiveness / performance | Do supported sizes, DPI, long labels, large datasets and asynchronous work behave well? |
| 12 | Real-world completeness | Do empty/loading/error/disabled/success flows, actual backend and docs support real tasks? |

## Deliverables and approval gates
- Evidence: task map, existing behavior, prioritized findings, before/after action counts when observed; cite source locations and actual captures.
- Design: IA, primary flows, responsive layout, component/token choices, states, keyboard/focus, accessibility, data behavior, performance/security/deployment constraints, measurable acceptance cases. Use the mode's [visual guide](visual.md); project design tokens override fallback values if they support the approved result.
- Approval: interview always requires explicit final design approval before full implementation. Audit/image can implement an already-approved design or clear implementation request; otherwise present the design first. Small scoped changes should not introduce redundant approval. Record assumptions and decisions.
- Implementation (only when requested): do not cut approved visual quality to fit a toolkit. Select the least complex stack that faithfully implements the design; compare alternatives on rendering fidelity, responsiveness/large data, startup/memory, packaging, offline access, OS/runtime requirements, maintenance and security. Reuse functioning backend/contracts; no fictional buttons or menus. Do not install new packages, change sensitive settings, send internal material externally, push/merge or destroy data without appropriate approval. Respect organization and project policies; use local synthetic data and local tools. External image services only if authorized and safe; never send internal code/images to unapproved services.
- Visual QA is independent of functional QA: run the shipped UI, capture the same task at realistic supported viewport sizes/DPI and states, compare side-by-side with approved reference. Inspect geometry, fonts, spacing, hierarchy, contrast, clipping, long labels, errors and focus/keyboard. Check primary CTA visibility, overflow, and real controls. Fix observable differences, recapture, repeat. If runtime unavailable, label prototype or frontend-only capture accurately and report native rendering unverified. Passing unit tests is not visual approval.
- Functional QA: run relevant tests and execute representative user task flows, including recovery/empty/loading; record actual outcomes and untested integration/performance. Do not claim completion without evidence.
- README: near the top, embed actual running app screenshots using relative paths and synthetic data, numbered primary workflow with instructions adjacent. An actual shipped frontend with mock bridge must be labeled as such. Do not label a generated mockup as actual. No download-only explanation; update visuals when UI changes; progressively disclose additional screens.

## Response format (scale to task)
1. Verdict/recommendation and scope.
2. Evidence and prioritized findings (severity, file:line or observation, impact, fix).
3. Design proposal (keep/remove/improve; layout, flows, visual tokens and states; choices and tradeoffs).
4. Acceptance table: task | before actions | after actions | observed result | unverified. Count only reproducible actions; estimates labeled.
5. For implementation: changed files, tests and screenshot paths, visual/functional pass separately, approval/push status and remaining risks. Never report an unrun test or a proposed design as complete.
