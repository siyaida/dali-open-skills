# Astro + Tailwind redesign starter

> A static, accessible, SEO-complete business site that builds in under a second and deploys
> to Netlify as plain files.

Filled with the fictional Orme Construction so it builds and audits out of the box. Replace
the content, tokens and images; keep the structure.

Measured on 2026-12-07 (local preview, Lighthouse 13.7.0, axe-core 4.14.1): Lighthouse 100 in
all four categories on mobile and desktop, zero axe violations at WCAG 2.2 A/AA, 6 pages built
in about 0.5 s.

## Stack

| Package | Version | Why |
|---|---|---|
| astro | ^7.4.14 | Static output, zero JS by default, `trailingSlash: 'always'` |
| tailwindcss + @tailwindcss/vite | ^4.3.5 | Tokens in CSS (`@theme`), no config file |
| @astrojs/sitemap | ^3.7.7 | `sitemap-index.xml`, thank-you page filtered out |

Node 22.23.4 or newer (Astro 7); Netlify builds with Node 24 (`netlify.toml`).

## Use it

```bash
cp -r "${CLAUDE_SKILL_DIR}/templates/astro-tailwind" site && cd site
npm install
npm run dev        # http://localhost:4321
npm run build      # writes dist/
npm run preview    # serves dist/ on http://localhost:4321
```

## What to change

| File | What it holds | Change |
|---|---|---|
| `src/data/site.js` | All copy: name, tagline, contact, nav, services, projects, stats | Fill from the crawl's `pages/*.md` and the brief. Keep the owner's facts. |
| `src/styles/global.css` | Colour and font tokens (`@theme`), focus ring, reduced motion | Brand tokens, checked with `scripts/contrast.mjs` |
| `astro.config.mjs` | `site` URL, trailing-slash policy, sitemap filter | The real production URL |
| `public/_redirects` | 301s from old URLs | Paste the reviewed lines from `seo-diff.mjs` |
| `public/robots.txt` | Sitemap pointer | The real domain |
| `public/favicon.svg` | Placeholder mark | The owner's mark |
| `src/pages/*.astro` | One file per page | Add or remove pages to match the URL map |
| `netlify.toml` | Build command, publish dir, headers, CSP | Add origins to the CSP only for services the site really uses |

## What is already done

- **SEO**: `Seo.astro` sets title, description, absolute canonical, Open Graph, Twitter card,
  optional `noindex`, and JSON-LD (`GeneralContractor` on the home page, `BreadcrumbList` on
  inner pages). The sitemap skips the thank-you page; 404 and thank-you pages are `noindex`.
- **Accessibility**: skip link, landmarks, one H1 per page, `aria-current` in the nav, a
  disclosure-button mobile menu (`aria-expanded`, `aria-controls`, Escape to close), focus ring
  with 3:1 contrast on light and dark sections, 44 px targets, labelled form fields with
  `autocomplete` and hints, `lang="fr"` on the French tagline, reduced-motion support.
- **Images**: `Placeholder.astro` stands in for every photo without confirmed rights. It is
  announced as an image with a description, carries the original URL in `data-source`, and
  `predeploy-check.mjs` counts the ones left.
- **Forms**: a Netlify form with a hidden honeypot and a thank-you page. Netlify form
  detection is off on new sites: enable it in the Netlify UI before launch.
- **Headers**: `nosniff`, referrer policy, permissions policy, frame denial, a same-origin CSP,
  and a one-year immutable cache for `/_astro/*`.

## Swapping placeholders for photos

```astro
---
import { Image } from 'astro:assets'
import hero from '../assets/hero.jpg' // licensed, in src/assets/
---
<Image src={hero} alt="Site manager on a concrete deck at sunrise" widths={[480, 960, 1440]}
  sizes="(min-width: 768px) 50vw, 100vw" loading="eager" fetchpriority="high" />
```

Astro generates WebP or AVIF sizes at build time. Use `loading="eager"` and
`fetchpriority="high"` on the hero image only.

## Several languages

Add `i18n: { defaultLocale: 'en', locales: ['en', 'fr', 'ar'], routing: { prefixDefaultLocale: false } }`
to `astro.config.mjs`, put translated pages under `src/pages/fr/` and `src/pages/ar/`, set
`lang` and `dir` in `Base.astro` from the locale, and add `hreflang` links in `Seo.astro`.
See `references/redesign-patterns.md` for right-to-left details.

## Limits

- No CMS. Content lives in `src/data/site.js`; connect a headless CMS or Astro content
  collections if the owner edits often.
- No fonts are bundled; "Inter" is used when installed and the system font otherwise. Self-host
  the brand font (for example an `@fontsource` package) and keep the CSP same-origin.
- Single language as shipped.
