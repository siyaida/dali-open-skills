# Brand analysis

Read this when turning the crawl's `brand.json` hints and the owner's brand guide into design
tokens, choosing fonts, or checking colour contrast.

## Sources, in order of trust

1. **The owner's brand guide** (colours, type, logo files, tone). Ask for it in Step 0.
2. **The logo file** from the owner (SVG preferred). Never trace or re-draw a logo you were not
   given; use the supplied file or a text wordmark until you have it.
3. **The live site's CSS**: `cssVariables` and `themeColor` in `brand.json` are deliberate
   choices, so weigh them higher than measured colours.
4. **Measured colours**: `brand.json.colors` lists colours weighted by painted area across up
   to five pages. Large backgrounds dominate, so whites and greys come first; the accent is
   usually a small weight on buttons and links. Measured colours describe the old site, which
   is often off-brand.

## Tokens

Keep the set small. Six colours and two type families cover most sites:

| Token | Role | Rule |
|---|---|---|
| `ink` | body text, dark surfaces | 7:1 or more on `paper` |
| `paper` | page background | slightly off-white is easier on the eye than `#FFFFFF` |
| `accent` | the brand colour: buttons, highlights, fills | text placed on it must reach 4.5:1 |
| `accent-ink` | the accent darkened until it reaches 4.5:1 on `paper` | used for links and small coloured text |
| `muted` | secondary surface | text on it must still reach 4.5:1 |
| `line` | borders and dividers | 3:1 against the background when the border is the only cue (inputs) |

In the Astro template, tokens live in `src/styles/global.css` as a Tailwind 4 `@theme` block,
so `--color-accent` becomes `bg-accent`, `text-accent` and so on:

```css
@import "tailwindcss";
@theme {
  --color-graphite: #23262b;   /* ink */
  --color-safety: #e8732a;     /* accent */
  --color-safety-ink: #a84a12; /* accent-ink */
  --color-concrete: #d9d6d0;   /* muted */
  --color-paper: #f7f6f3;
  --font-sans: "Inter", ui-sans-serif, system-ui, sans-serif;
}
```

## Contrast, before building

Check every pairing the design will use:

```bash
node "${CLAUDE_SKILL_DIR}/scripts/contrast.mjs" --palette "ink=#23262B,accent=#E8732A,accent-ink=#A84A12,muted=#D9D6D0,paper=#F7F6F3,white=#FFFFFF"
```

WCAG 2.2 AA thresholds: 4.5:1 for normal text; 3:1 for large text (24 px, or 18.66 px bold),
for icons and for the borders of controls (1.4.11). The ratio is symmetric, so a pair that
works one way round also works the other.

Typical findings and fixes:

- **A bright accent fails as text on white.** Orange `#E8732A` is 3.04:1 on white and 2.81:1
  on off-white. Keep it as a fill with dark text on it (5.00:1 with `#23262B`) and add an
  `accent-ink` shade for links (`#A84A12`: 5.75:1 on white, 5.32:1 on `#F7F6F3`).
- **White text on the accent fails** for the same reason. Dark text on a bright accent is
  usually the fix, and it often looks more confident.
- **Grey body text** below `#767676` on white fails. The example's old site used `#888888`
  (3.54:1).
- **Text over photos** needs a scrim or a solid panel; check the worst part of the image, or
  give the text its own background.

To darken an accent for text, step its lightness down in OKLCH (`oklch(from #E8732A calc(l - 0.15) c h)`
in a browser console) or by hand in a colour tool, and re-run the check until it passes.

## Fonts

- Note `brand.json.fonts` and what the guide specifies. Old sites often fall back to a
  system serif because a web font failed to load: check the CSS before concluding the brand
  uses Times.
- Proprietary fonts need a web licence the owner holds. Without one, pick an open-licence
  font with similar proportions (x-height, width, stroke contrast), and say so in the hand-over.
- Self-host fonts (for example from the `@fontsource` packages) rather than loading them from
  a third-party CDN: one less origin, no visitor data sent elsewhere, and it works under a
  strict Content Security Policy.
- Two families at most, four weights at most. Subset for the languages the site uses and add
  a script-appropriate family for Arabic, Hebrew or CJK text.
- Use `font-display: swap` and a metric-matched fallback to keep layout shift near zero.

## Tone

Read three pages of the old copy and write down, in one line each: who it speaks to, how
formal it is, what it promises, and what proof it offers (years, projects, certifications).
Keep the proof. Rewrite for clarity only with the owner's approval, and never add claims.
