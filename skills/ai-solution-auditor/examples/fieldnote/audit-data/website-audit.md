# Website audit: Fieldnote
Date: 2026-12-07 · Environment: production (www) and staging (app) · Assessed by: website-auditor

## Scores
| Dimension | Score | Status | One-line reason |
|---|---|---|---|
| Performance | 5/10 | Yellow | Mobile LCP 3.9 s at p75 (field) on the home page |
| UX | 6/10 | Yellow | Clear onboarding; Arabic editor layout breaks |
| Accessibility | 6/10 | Yellow | Lighthouse 78; unlabeled onboarding fields |
| SEO | 7/10 | Green | Sound basics; no Open Graph image |
| Code quality | 6/10 | Yellow | Direction handled with left/right CSS, not logical properties |

## Findings
| ID | Severity | Finding | Evidence | Recommended fix | Effort |
|---|---|---|---|---|---|
| WEB-01 | High | Slow mobile home page | PageSpeed field data: LCP 3.9 s p75; hero image is a 1.8 MB PNG | Serve AVIF/WebP at display size, preload the hero | S |
| WEB-02 | High | Arabic editor does not mirror | `dir="rtl"` on `<html>`, but toolbar and tables use `margin-left`/`left:` (src/editor/*.css) | Move to CSS logical properties, test every editor view in Arabic | M |
| WEB-03 | Medium | 14 onboarding fields without labels | Lighthouse accessibility 78; axe "label" rule | Add visible labels and `aria-describedby` for hints | S |
| WEB-04 | Low | No Open Graph image | No `og:image` on www pages | Add a 1200×630 image per page type | S |

## Not assessed
- INP in the field for the app (not enough traffic in the Chrome UX Report)

## Questions for the owner
- Which Arabic export format do customers need first: DOCX or PDF?
