# Enhancement patterns (token-based, behaviour-free)

Every snippet reads the variables written by `scripts/brand_tokens.py` (`--brand-*`,
`--font-*`). Nothing here changes markup semantics, ids, names or handlers. Put new rules in one
file (for example `styles/brand-enhancements.css`) loaded after the original styles, so the
diff stays small and the upstream merge stays easy.

## Light (always)

```css
/* brand-tokens/brand.css is imported first */
body {
  background: var(--brand-background);
  color: var(--brand-text);
  font-family: var(--font-sans);
}
a { color: var(--brand-primary-strong); }   /* passes 4.5:1 even when the raw primary does not */
code, pre, kbd { font-family: var(--font-mono); }
.btn-primary, button[type="submit"] {
  background: var(--brand-primary);
  color: var(--brand-on-primary);
}
```

Map tokens into the project's own system instead of overriding everywhere:

- **Tailwind v4** (CSS-first config): paste `brand-tokens/tailwind.theme.css` into the main CSS
  after `@import "tailwindcss";`; utilities like `bg-brand-primary` and `font-arabic` appear.
- **Tailwind v3**: merge `brand-tokens/tailwind.brand.cjs` into `tailwind.config.js`
  `theme.extend`.
- **CSS variables already present**: point the original variables at the brand ones
  (`--primary: var(--brand-primary);`) rather than renaming them; code may read them.
- **Component libraries** (MUI, Chakra, shadcn/ui, Vuetify): change the theme object or theme
  CSS variables only.

## Medium

```css
:root {
  --space-1: .25rem; --space-2: .5rem; --space-3: .75rem; --space-4: 1rem;
  --space-6: 1.5rem; --space-8: 2rem; --space-12: 3rem; --radius: .625rem;
}
h1 { font-size: clamp(2rem, 4.5vw, 3.25rem); line-height: 1.1; letter-spacing: -0.01em; }
h2 { font-size: clamp(1.5rem, 3vw, 2.25rem); line-height: 1.2; }
h3 { font-size: clamp(1.2rem, 2vw, 1.5rem); line-height: 1.3; }
p, li { line-height: 1.6; max-width: 72ch; }

/* Transition only what changes; never `transition: all` (it animates layout and costs paint). */
a, button, .card { transition: color .15s ease, background-color .15s ease,
                   box-shadow .15s ease, transform .15s ease; }
button:hover:not(:disabled) { transform: translateY(-1px); }
:focus-visible { outline: 2px solid var(--brand-primary-strong); outline-offset: 2px; }

/* Touch targets */
button, [role="button"], input[type="submit"] { min-height: 44px; }

/* Arabic and other cursive scripts: no letter-spacing, ever. */
:root[dir="rtl"] h1, :root[dir="rtl"] h2, :root[dir="rtl"] h3 { letter-spacing: 0; }
```

## Full

Motion is progressive enhancement: content stays visible without JavaScript and for users who
ask for reduced motion.

```css
@media (prefers-reduced-motion: no-preference) {
  .js .reveal { opacity: 0; transform: translateY(16px);
                transition: opacity .5s ease, transform .5s ease; }
  .js .reveal.is-visible { opacity: 1; transform: none; }
}
.surface {
  background: var(--brand-surface);
  border: 1px solid var(--brand-border);
  border-radius: calc(var(--radius) * 1.5);
}
```

```js
// Add in a new file; touches no existing handlers.
document.documentElement.classList.add('js');
if (!matchMedia('(prefers-reduced-motion: reduce)').matches && 'IntersectionObserver' in window) {
  const io = new IntersectionObserver((entries) => {
    for (const e of entries) if (e.isIntersecting) { e.target.classList.add('is-visible'); io.unobserve(e.target); }
  }, { threshold: 0.15 });
  document.querySelectorAll('.reveal').forEach((el) => io.observe(el));
}
```

Adding the `reveal` class is a markup change: allowed only as an extra class on existing
elements, never by restructuring them. `verify_unchanged.py` will list those files as
text-only; the DOM contract must still match.

Glass effects (`backdrop-filter`) only on a solid fallback background, and only on light
surfaces where text contrast still passes.

## Meta and icons

`brand-tokens/head.html` holds the font links, `theme-color`, title, description and Open Graph
tags. Replace values in the existing `<head>` (or the framework's metadata API), do not add
duplicates. Icons to replace in place: `favicon.ico`, `favicon.svg`, `apple-touch-icon.png`
(180x180), manifest icons (192 and 512), `og-image.png` (1200x630).

Rasterise the SVG logo with any of: `magick logo.svg -resize 512x512 icon-512.png`
(ImageMagick 7), `rsvg-convert -w 512 logo.svg -o icon-512.png`, or a Playwright screenshot of
the SVG.
