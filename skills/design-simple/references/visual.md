# Simple — visual system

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
| Canvas / sidebar / surface | #FAFAFB / #F1F2F4 / #FFFFFF |
| Text / secondary | #252A31 / #626B76 |
| Subtle border | #DFE2E6 |
| Accent / selected | #1769C5 / #E8F0FB |
| Success / warning / error | #237B55 / #925A0B / #B32635 |
| Font | system-ui, Segoe UI, Malgun Gothic, sans-serif; weight 400/500/600/700 |
| Radius | control 6–8; panel 8–10 |
| Depth | none for ordinary surfaces; subtle shadow for popover/dialog only |
| Motion | 100–160ms feedback; no ornamental animation |

## Application
- Preserve complete workflows, actual data/status, accessibility, visual precision, responsiveness, testing and documentation. Remove ornamental gradients, illustrations, big brand headers, duplicate cards, unnecessary shadows and decorative movement.
- Choose quiet neutral surfaces, one accent, clear borders and consistent visual rhythm. Use compact headers and direct lists. Start around 40–48 px per row, 48–56 for two-line content; dense data may use 32–40 if appropriate. Do not cram content or shrink important type.
- Use a clean flat CTA and restrained selection tint with text/icon cues. Keep primary actions accessible and predictable; avoid hide-and-seek minimalism.
- Aim for calm daily-use native productivity software, not an unfinished admin form. Retain approved IA and functions when switching from Premium; change only the visual expression and unnecessary decoration.
