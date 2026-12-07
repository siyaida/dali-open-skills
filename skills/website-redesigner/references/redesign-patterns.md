# Redesign patterns

Read this when deciding page structure, navigation, motion and visual effects, or when the
site needs several languages or a right-to-left script.

## Start from the content, not a style

A redesign that ranks and converts usually does fewer things, more clearly:

1. **One job per page.** Write it down ("get a quote request", "show the projects"). Every
   section either supports that job or goes.
2. **Lead with the answer.** The first screen says what the business does, for whom, where,
   and the next step. The old site's best sentence is often buried in paragraph four.
3. **Proof near the claim.** Numbers, projects, certifications and testimonials sit next to
   what they prove, not on a separate page.
4. **One primary action** per screen, styled as the only filled button. Secondary actions are
   outlined or text links.
5. **Short pages for short content.** Do not pad a four-paragraph page into a scrolling
   landing page.

## Page skeleton that fits most service businesses

| Section | Content | Notes |
|---|---|---|
| Header | logo, 3 to 6 nav items, one action (call, quote) | sticky only if it is short; never hide focus under it |
| Hero | H1 with the offer, one sentence, primary and secondary action, one image | the H1 is text, not part of the image |
| Proof strip | 3 facts with numbers the owner confirmed | no counters that animate from zero |
| Services or products | 3 to 6 cards, each with a link | equal-height cards, real headings |
| Work or case studies | 3 recent items with year and one line each | real photos only; placeholders until then |
| About or process | how they work, who they are | the old About page usually merges here |
| Contact | form with labels, phone, address, hours | `autocomplete` on every field |
| Footer | address, links, legal | repeat the contact details as text |

## Navigation

- Keep the old main sections recognisable; returning visitors and search snippets rely on them.
- Mobile menu: a real `<button>` with `aria-expanded` and `aria-controls`, the list in the DOM,
  closed with Escape, focus returned to the button.
- Mark the current page with `aria-current="page"`, not only a colour.
- Targets at least 24 by 24 CSS px (WCAG 2.5.8); 44 by 44 is kinder on phones.

## Layout and type

- Mobile-first, then two or three breakpoints where the content breaks, not at device widths.
- Measure 60 to 75 characters for body text; `max-w-prose` in Tailwind.
- Fluid headings with `clamp()`, body text 16 to 18 px, line height 1.5 or more for body text.
- Use CSS grid for card sets; `repeat(auto-fit, minmax(16rem, 1fr))` avoids breakpoint math.
- Reserve image space with `width`, `height` or `aspect-ratio` to keep layout shift at zero.

## Images

- Placeholders until rights are confirmed (the template's `Placeholder` component). Each
  one carries the original URL in `data-source` and a description of the photo needed.
- Licensed photos: AVIF or WebP, sized for their slot, `loading="lazy"` below the fold,
  `fetchpriority="high"` on the hero image only. Astro's `<Image>` handles formats and sizes.
- Alt text describes what the image shows for this page's purpose; decorative images get
  `alt=""`.

## Motion and effects

- Motion explains (a menu opening, a section appearing) or it goes. No scroll-jacking, no
  parallax on body text, no auto-playing carousels.
- Wrap every animation in `@media (prefers-reduced-motion: no-preference)` or remove it under
  `reduce`. The template's global CSS already does this.
- Reveal-on-scroll: content must be visible without JavaScript and to search engines. Start
  visible, animate only when the observer runs, and never leave text at `opacity: 0`.
- Glass effects (`backdrop-filter`) are fine on overlays with a solid fallback, but text
  contrast must be checked against the worst background behind them. Avoid them for body text.
- Heavy effects (video backgrounds, WebGL) need a reason, a poster image and a budget; see the
  `3d-websites` skill in the same plugin for 3D.

## Several languages

- One URL per language: `/` for the default, `/fr/`, `/ar/` for the others (Astro i18n
  routing supports this with `i18n.locales` and `routing.prefixDefaultLocale: false`).
- Every page sets `<html lang>` (and `dir="rtl"` for Arabic, Hebrew, Persian, Urdu).
- `hreflang` alternates on every page, each pointing to the others and to itself, plus
  `x-default`. Keep old language URLs or redirect them like any other URL.
- A visible language switcher that names each language in itself ("Français", "العربية"),
  with `lang` on each link.
- Never machine-translate published copy without a native reviewer; mark untranslated pages
  as such instead.

## Right-to-left layouts

- Use logical properties: `margin-inline-start`, `padding-inline-end`, `inset-inline-start`,
  `text-align: start`. Tailwind 4 has `ms-*`, `me-*`, `ps-*`, `pe-*`, `start-*`, `end-*`
  and the `rtl:` variant.
- Mirror directional icons (arrows, chevrons) with `rtl:-scale-x-100`; do not mirror logos,
  media controls or numbers.
- Pick a font made for the script (Noto Sans Arabic, IBM Plex Sans Arabic and similar) and
  raise the line height a little; Arabic needs more vertical room than Latin.
- Mixed-direction strings (phone numbers, emails, product codes) inside RTL text need
  `<bdi>` or `dir="ltr"` on the inline element.
- Screenshot the RTL pages at all three viewports; RTL bugs are easy to see and easy to miss
  in code review.
