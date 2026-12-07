# Accessibility: WCAG 2.2 AA

Read this when checking the new site by hand after `a11y.mjs`, when a criterion is unclear,
or when the owner asks what "WCAG 2.2 AA" covers.

WCAG 2.2 has been a W3C Recommendation since October 2023 and is the current version. It
adds nine success criteria to 2.1 (six at A or AA) and removes 4.1.1 Parsing. Automated tools,
`a11y.mjs` included, catch only part of the failures; the manual checks below are not optional.

## What the script checks

- axe-core with the `wcag2a`, `wcag2aa`, `wcag21a`, `wcag21aa` and `wcag22aa` tags (contrast,
  names, alt text, labels, landmarks, `lang`, ARIA misuse, target size and more), at mobile and
  desktop widths.
- **Focus**: tabs through the first 25 stops on desktop and lists elements that show no
  outline or box shadow when focused.
- **Text at 200%**: doubles the root font size and reports horizontal overflow.

"Needs review" items are cases axe could not decide (often text over a gradient or image).
Check each one by eye or with `contrast.mjs`; do not ignore them.

## New in WCAG 2.2 at A and AA

| Criterion | Level | What to check |
|---|---|---|
| 2.4.11 Focus Not Obscured (Minimum) | AA | A sticky header, cookie banner or chat button never fully hides the focused element. Fix with `scroll-padding-top` equal to the header height. |
| 2.5.7 Dragging Movements | AA | Anything done by dragging (sliders, carousels, maps, reordering) also works with single clicks or taps. |
| 2.5.8 Target Size (Minimum) | AA | Click and tap targets are at least 24 by 24 CSS px, or have enough space around them. Inline links in text are exempt. |
| 3.2.6 Consistent Help | A | Contact details or a help link, if present, appear in the same place on every page. |
| 3.3.7 Redundant Entry | A | A multi-step form does not ask for the same information twice. |
| 3.3.8 Accessible Authentication (Minimum) | AA | No login step relies on a memory or puzzle test without an alternative; paste and password managers work. |

(2.4.12, 2.4.13 and 3.3.9 are AAA.)

## Manual checklist

Do these on the local preview or the draft deploy, on at least one page of each template.

**Keyboard**
- [ ] Tab from the address bar: the first stop is a "Skip to content" link that works.
- [ ] Every link, button and field is reachable in a sensible order; nothing is skipped.
- [ ] Focus is always visible and never hidden under a sticky element (2.4.7, 2.4.11).
- [ ] The mobile menu opens with Enter or Space, closes with Escape, and focus returns to the
      button.
- [ ] No keyboard trap (embedded maps and video players are the usual suspects).

**Screen reader** (VoiceOver on macOS or iOS, NVDA on Windows, TalkBack on Android)
- [ ] The page title says which page this is.
- [ ] Headings make an outline: one H1, no skipped levels used for styling.
- [ ] Landmarks: `header`, `nav` (with a label if there are several), `main`, `footer`.
- [ ] Images: informative ones described, decorative ones silent (`alt=""`), placeholders
      announced as placeholders.
- [ ] Links make sense out of context ("See our projects", not "Click here").
- [ ] Form fields announce their label, hint, required state and errors.

**Visual**
- [ ] Contrast checked for every text and background pairing, including hover, focus and
      disabled states and text over images.
- [ ] Input borders and icons reach 3:1 when they are the only visual cue (1.4.11).
- [ ] Reflow: at 320 CSS px wide (or 400% zoom on desktop) there is no horizontal scrolling
      and nothing is cut off (1.4.10).
- [ ] Text spacing: with line height 1.5, paragraph spacing 2, letter spacing 0.12 em and word
      spacing 0.16 em applied (a bookmarklet does this), nothing overlaps (1.4.12).
- [ ] Colour is never the only way information is shown (links in text are underlined;
      errors have text, not only a red border).

**Motion and media**
- [ ] With "reduce motion" switched on in the OS, nothing slides, parallaxes or auto-plays.
- [ ] Anything that moves for more than 5 seconds can be paused.
- [ ] Videos have captions; audio has a transcript.

**Forms**
- [ ] Every field has a visible `<label>`; placeholders are not labels.
- [ ] `autocomplete` on personal fields (`name`, `email`, `tel`, `street-address`).
- [ ] Errors say what is wrong and how to fix it, next to the field and in a summary, and are
      announced (an `aria-live` region or focus moved to the summary).
- [ ] The honeypot field is hidden from everyone (`class="hidden"` plus `aria-hidden`,
      `tabindex="-1"`), so screen readers do not offer it.

**Language**
- [ ] `<html lang>` on every page; `lang` on passages in another language (the template marks
      the French tagline with `lang="fr"`).
- [ ] `dir="rtl"` on right-to-left pages, with layout checked at three widths.

## Reporting

In the hand-over, give the before and after `a11y-report.md`, state which manual checks were
done with which screen reader and browser, and list anything left open. Do not call a site
"WCAG compliant" on the strength of automated scores; say "no automated violations and the
manual checks listed passed".

## Sources

- WCAG 2.2: https://www.w3.org/TR/WCAG22/
- What is new in 2.2: https://www.w3.org/WAI/standards-guidelines/wcag/new-in-22/
- Understanding 2.5.8 Target Size (Minimum): https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html
- axe-core rule list by tag: https://github.com/dequelabs/axe-core/blob/develop/doc/rule-descriptions.md
