# Premium — visual system

## Use these values as a starting point, not a template
Existing coherent project tokens and approved references take precedence. Adapt accent, density, icon family, shape and visual identity to the product, audience and device. Never force a single palette onto every product. Specify tokens for light/dark if supported; check actual contrast rather than trusting hex values. Prefer OS/system fonts with appropriate local language fallback (e.g. Korean: Malgun Gothic / Noto Sans CJK KR); no unapproved remote fonts/CDNs. Use accessible keyboard focus, labels, target sizes and reduced-motion preferences. Scale with DPI; validate on supported displays.

## Shared component behavior
- Frequent work objects are visible, searchable, selectable; use list/table/virtualized grid as data warrants. Avoid both hidden dropdown-only selection and duplicate card navigation. Keep labels and data aligned, preserve scroll/selection/filter on refresh where safe.
- Make primary action and selected target/expected outcome visible together; use sticky/footer CTA for long forms when it prevents scrolling, never cover content. One primary action per scope. Secondary/tertiary actions quieter; do not fake enabled controls.
- Status: neutral/unknown vs success, warning, error with text or icon; never color alone. Use determinate progress bar or ring only with real measurable progress, indeterminate indicator for unknown duration; no fake percentages. Show actionable errors, retry/cancel only when supported.
- Use consistent inline vector icons (16–20 px typical), typography and spacing. Placeholders are not labels. Normal text contrast target WCAG AA 4.5:1 (large text 3:1); interactive boundaries and focus indicators target 3:1 against adjacent color. Typical desktop controls 36–44 px, touch target 44 px when touch supported; table density may vary with context. Body 13–15 px desktop, labels 12–14, supporting text 11–13 only when readable; title 20–28, compact section 15–18. Prefer 4/8 px spacing increments, 12–16 px control groups, 20–32 px major gaps. These are CSS logical pixels or equivalent, not mandatory physical dimensions.
- Motion supports feedback and orientation; no blocking spectacle. Use short reversible transitions, honor reduced motion. Test narrow/minimum size, high DPI, long localized strings and data extremes.

## Starting tokens (adapt to product)
| Token | Example light mode |
|---|---|
| Canvas / sidebar / surface | #F6F8FB / #EEF2F7 / #FFFFFF |
| Text / secondary | #1D2634 / #59677A |
| Subtle border | #DCE3EC |
| Accent / selected | #1768E5 / #EAF2FF |
| Success / warning / error | #237B55 / #925A0B / #B32635 |
| Font | system-ui, Segoe UI, Malgun Gothic, sans-serif; weight 400/500/600/700 |
| Radius | control 8–10; panel 12–16; compact chip 6–8 |
| Depth | 0 2px 8px rgba(30,48,78,.07); larger elevation only for overlays |
| Motion | 120–200ms ease-out; reduced motion removes decorative transitions |

## Application
- Combine refined Apple-like craft with information-first Linear/Raycast-style efficiency. Brand graphics, subtle gradient, layered panels, tasteful shadows and micro-interactions may enrich the experience when they support identity, hierarchy or feedback. No decorative duplication, excessive hero, glass effect that reduces readability, or card spam.
- Use a clear typographic hierarchy and deliberate visual rhythm; distribute detail where it supports comprehension. For desktop lists start around 44–56 px per row (two-line identity may require more); dense tables can be 32–40 if legible. Active item uses selection tint plus a non-color cue.
- Prefer a refined CTA with clear label and modest depth; prominent selected action/status rather than multiple competing buttons. Avoid ornamental icons on every label.
- For complex workspaces allocate most space to actual work objects, not branding. Design first screen for immediate action, preserve enough whitespace for comfortable scanning.
