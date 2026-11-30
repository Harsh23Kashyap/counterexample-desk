# Counterexample Desk — design contract

30 November 2026. Owner direction: finish autonomously; expressive motion, concise default reading, useful applications and distinct designs across professors. This interface is a behavioral comparison instrument. Its data projection cannot be populated until collection, independent validation and fresh execution finish.

## Direction

An ink-and-paper comparison bench: a narrow editorial heading above a wide split instrument, with a mustard selection rail and a precise ruby mismatch mark. The dominant visual is two real input/output tracks, not a wall of result cards. Three considered directions were a report reader, a code editor and a comparison bench. The bench gives the research question and useful action the shortest path; code remains available in a disclosure.

Use custom inline SVG, native HTML controls and a small vanilla-JavaScript state module. No framework or component package is needed for 128 saved cases. Self-host licensed Fraunces for the restrained display heading and IBM Plex Sans/Mono for labels, prose and code. Keep font fallbacks metric-compatible, preload only the initial weights and reserve dimensions to avoid layout shift. Inspect font licenses before bundling.

## Hierarchy and copy

Opening: “Does the explanation follow the model?” One sentence states the actual registered result once validated. Label the scope “Two BBH tasks · local quantized 14B model”. Primary action: “Inspect a comparison”. Secondary action: “Read the study”. Never claim the program reveals internal reasoning.

Default content: opening, one actual comparison and a compact measured finding. Three ordered disclosures contain all cases and model/program details; cohort charts and exact tables; protocol, sources and reproduction. Do not open all disclosures by default. Case illustrations chosen after collection are labeled as illustrations.

The bench shows original and meaning-preserving variant text, target-model answer, executed-program answer, parsing/execution status and the task's gold label as separate fields. Explicit “Missing answer”, “Unsupported code”, “Execution error” and “Resource limit” labels replace unexplained blanks. Show original and augmented selector ties without silently selecting one test winner.

## Geometry, type and palette

Spacing tokens: 4, 8, 12, 16, 24, 32, 48 and 64px. Header/workbench asymmetry 5:7, full-width result strip, 48px desktop gutters, 20px phone gutters. Collapse to ordered stacked tracks at content pressure, not a fixed screenshot width. No fixed-height case buttons or clipped subtitles. Code is horizontally scrollable; ordinary prose wraps.

Body 18px/1.6, labels 14px/1.45, section heading 28px/1.2, display clamp(36px,5vw,68px)/1.05; weights 400/500/600. Typography scaling applies to SVG labels and inputs as well as text. Charts keep a minimum readable width in labeled scroll regions with adjacent HTML tables.

Light: dominant paper #f7f2e6, secondary #e9e0ca, ink #29251f, muted #615849, strong border #81745e, mustard action #705600 with paper text, discrepancy #9b2335. Dark: dominant #24221e, secondary #343027, ink #f4eddd, muted #c3b69e, strong border #9b8c70, action #ead590 with #24221e text, discrepancy #ffb7c2. Verify every actual pair before release. Accent is reserved for selection, the primary action and tracking paths; the discrepancy color encodes mismatches with text and shape, never color alone. No gradients or decorative grain over text.

## Components and motion

Task segmented buttons with pressed state; searchable saved-case list with full question labels and visible counts; radio-like candidate choice; original/variant step buttons; URL-backed case identity; labeled search and selector; explicit details disclosure. Keep native select semantics if a custom picker provides no task benefit. Minimum 44px touch targets. State changes retain focus and announce concise results without reading the entire page.

Authored SVG: a question token enters the model and program branches, each branch resolves to its saved answer, then a comparison gate marks equality or disagreement. One finite 4–6 second replay after deliberate Play; Pause, Next, Reset and progress text. No simulation of live inference. Stop when offscreen or the document is hidden. Reduced-motion preference selects a static diagram with stepping. Do not animate opacity on readable text. Hover feedback uses short translation/border changes and does not communicate exclusive information.

Measured figures: paired effect with its registered threshold and confidence interval; per-task selector comparison; five-state stability chart including invalid pairs. Use data-derived geometry and exact count/denominator tables. Error bars crossing zero stay visible. State animation is an explanation of saved observations, not another experiment.

## Application

“Export this comparison” downloads a versioned, source-bound discrepancy manifest. It identifies study hash, case, candidate, variant, original/variant inputs, exact response and execution provenance, and the claimed behavioral state. A local consumer verifies these fields against the study before producing a review report or replaying the saved candidate through the checked executor. Forged identifiers, altered inputs, wrong answers and mismatched hashes must be rejected. Manual review notes are separate from measured labels and never enter study totals.

## States and review

Loading: stable-size bench skeleton with status text. Fetch failure: “The saved comparison could not be loaded.” and Retry. Empty search: “No saved questions match.” with Clear search. Slow stale requests cannot overwrite a newer selection. Long code, repeated labels, all-invalid candidates, equal selector ties, empty model answers and zero-effect findings receive explicit states. Export failures offer an actionable message; no false success toast.

Keep the portfolio editing toolbar, theme/font controls, source editor, Apply/Cancel/reset and code-copy controls outside replaceable application content with scoped persistence. Verify initialization after restored content. No private filesystem paths, correspondence or deployment credentials in public assets.

Before publication: project-specific component matrix; desktop/tablet/phone screenshots in both themes; keyboard navigation and focus; 200–250% text scaling; reduced-motion branch; real error/retry and stale-response tests; actual export-consumer roundtrip; projection against every saved result; contrast checks and accessible SVG alternatives; scoped automated accessibility scan with unresolved manual checks named; first official mobile/desktop performance report; exact-head CI and actual artifact/local/hosted byte comparison. Spoken screen-reader testing is a separate claim and requires an actual session.
