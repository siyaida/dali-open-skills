// The one template. scripts/render.mjs calls renderPage() once per language and writes
// index.html (ar), ar/index.html, en/index.html, fr/index.html. All copy is in the markup.
// Markup contract: the classes and ids used here are what src/styles/*.css and src/beats/*.js read.

const esc = (s) => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

/** display typography: a word of one or two letters never ends a line ("le / lin", "se / souvient", "في /
 *  الجزيرة"): it is tied to the next word with a no-break space. Used on headlines and short display lines. */
const tie = (s) => String(s ?? '').replace(/(?<=^|[\s\u00A0(«])([\p{L}’']{1,2})[ \t]+(?=\S)/gu, '$1\u00A0');

/** headline with its emphasised words wrapped in <em>. The emphasis always covers whole words: an Arabic
 *  prefix attached to the first word (و, ب, ل…) goes inside it, so a line can never break inside a word. */
function emph(headline, em) {
  const h = tie(headline), e0 = tie(em);
  let i = e0 ? h.indexOf(e0) : -1;
  if (i < 0) return esc(h);
  let j = i + e0.length;
  while (i > 0 && /[\p{L}\p{M}]/u.test(h[i - 1])) i--;
  while (j < h.length && /[\p{L}\p{M}]/u.test(h[j])) j++;
  // the line-reveal (SplitText) measures words as separate boxes, so a break could open at the <em> edges:
  // a short word tied to the emphasis and the punctuation that follows it are held with it in a no-wrap span
  let a = i, b = j;
  if (h[a - 1] === '\u00A0') { a--; while (a > 0 && h[a - 1] !== ' ') a--; }
  while (b < h.length && /[.,;:!?…،؛»)]/u.test(h[b])) b++;
  // the punctuation after the italic is its own span so CSS can kern it in (an upright full stop after an italic
  // letter otherwise sits a visible hair away, like a space before the point)
  const pu = h.slice(j, b);
  return `${esc(h.slice(0, a))}<span class="nobr">${esc(h.slice(a, i))}<em>${esc(h.slice(i, j))}</em>${pu ? `<span class="pu">${esc(pu)}</span>` : ''}</span>${esc(h.slice(b))}`;
}
const pad2 = (n) => String(n).padStart(2, '0');
/** the Netlify form name (postbuild checks it is present on every page) */
export const FORM = 'contact';

/** 404.html — one page in the three languages (Netlify serves it for any missing path). The arcs have parted
 *  and the drop has fallen out of the mark: the thread ends here. Lines are ours, kept to the house's voice. */
const vbOf = (geo) => `${geo.viewBox.x} ${geo.viewBox.y} ${geo.viewBox.w} ${geo.viewBox.h}`;
/** the mark's proportions as CSS custom properties (aspect-ratio of the mark box, width per unit of height) */
const markVars = (geo) => `--mark-ar:${geo.viewBox.w}/${geo.viewBox.h};--mark-k:${(geo.viewBox.w / geo.viewBox.h).toFixed(4)}`;

export function render404({ tokens, paths, geo, fontPreloads }) {
  const VB = vbOf(geo);
  const lines = [
    { lang: 'ar', dir: 'rtl', line: 'هنا ينتهي الخيط.', sub: 'هذه الصفحة ليست في الدار.', link: 'العودة إلى البداية', href: '/ar/' },
    { lang: 'en', dir: 'ltr', line: 'The thread ends here.', sub: 'This page is not part of the house.', link: 'Back to the beginning', href: '/en/' },
    { lang: 'fr', dir: 'ltr', line: 'Le fil s’arrête ici.', sub: 'Cette page n’est pas dans la maison.', link: 'Revenir au début', href: '/fr/' },
  ];
  return `<!doctype html>
<html lang="en" dir="ltr" class="nf" style="${markVars(geo)}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>404 · ${esc(tokens.name.en)} · ${esc(tokens.name.ar)}</title>
<meta name="robots" content="noindex,nofollow">
<meta name="theme-color" content="#140E0B">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
${fontPreloads.map((f) => `<link rel="preload" as="font" type="font/woff2" crossorigin href="${f}">`).join('\n')}
<link rel="stylesheet" href="/src/styles/notfound.css">
</head>
<body>
<svg class="sprite" width="0" height="0" aria-hidden="true" focusable="false"><defs><path id="m-upper" d="${paths.upper}"/><path id="m-lower" d="${paths.lower}"/><path id="m-drop" d="${paths.drop}"/></defs></svg>
<main class="nf__main">
  <a class="nf__brand" href="/" aria-label="${esc(`${tokens.name.en} · ${tokens.name.ar}`)}">
    <svg class="nf__mark" viewBox="${VB}" aria-hidden="true" focusable="false"><use class="nf__u" href="#m-upper"/><use class="nf__l" href="#m-lower"/><use class="nf__d" href="#m-drop"/></svg>
  </a>
  <p class="nf__code" aria-hidden="true">404</p>
  <div class="nf__lines">
${lines.map((l) => `    <section class="nf__lang" lang="${l.lang}" dir="${l.dir}"><h1 class="nf__line">${esc(l.line)}</h1><p class="nf__sub">${esc(l.sub)}</p><a class="nf__link" href="${l.href}" hreflang="${l.lang}">${esc(l.link)}<i aria-hidden="true"></i></a></section>`).join('\n')}
  </div>
</main>
<p class="nf__foot"><span lang="en">${esc(tokens.name.en)}</span><i aria-hidden="true"></i><span lang="ar" dir="rtl">${esc(tokens.name.ar)}</span></p>
</body>
</html>
`;
}

export function renderPage({ lang, dir, copy: c, assets: A, tokens, scents, paths, geo, fontPreloads, siteUrl = '' }) {
  // absolute URLs for hreflang and Open Graph when the deploy URL is known (SITE_URL, or Netlify's URL at build
  // time); root-relative otherwise. There is deliberately no canonical link: the page is noindex.
  const site = String(siteUrl || '').replace(/\/+$/, '');
  const VB = vbOf(geo), DROP_VB = geo.dropViewBox;
  const isAr = lang === 'ar';
  const latin = { name: tokens.name.en, base: tokens.baseline[lang === 'fr' ? 'fr' : 'en'] };
  const arabic = { name: tokens.name.ar, base: tokens.baseline.ar };
  const altText = (key, fallback) => c.alt?.[key] || fallback || '';
  // Arabic pages: Latin runs inside Arabic sentences (a French quote, a brand name in brackets, I'M GREEN) are
  // isolated with <bdi>, so their punctuation can never be reordered by the bidi algorithm in any browser
  const bidi = (str) => {
    const t = esc(str);
    if (!isAr) return t;
    return t.replace(/«[^«»]*[A-Za-z][^«»]*»/g, (m) => `<bdi lang="fr">${m}</bdi>`)
      .replace(/\(([A-Za-z][^()]*)\)/g, (m, inner) => `(<bdi lang="en">${inner}</bdi>)`)
      .replace(/(^|[^>A-Za-z])((?:[A-Z][A-Za-z’']*)(?:[ \u00A0][A-Z][A-Za-z’']*)*)(?![^<]*<\/bdi>)/g, (m, pre, latin) => `${pre}<bdi>${latin}</bdi>`);
  };

  // ------------------------------------------------------------------------------------ helpers
  const mark = (cls = '', { label = '', parts = true } = {}) =>
    `<svg class="mark ${cls}" viewBox="${VB}" ${label ? `role="img" aria-label="${esc(label)}"` : 'aria-hidden="true"'} focusable="false">` +
    `<use class="mark__upper" href="#m-upper"/><use class="mark__lower" href="#m-lower"/>${parts ? '<use class="mark__drop" href="#m-drop"/>' : ''}</svg>`;

  const lockup = (which, cls = '') => {
    const L = which === 'ar' ? arabic : latin;
    return `<span class="lockup lockup--${which === 'ar' ? 'ar' : 'lat'} ${cls}" ${which === 'ar' ? 'lang="ar" dir="rtl"' : `lang="${lang === 'fr' ? 'fr' : 'en'}" dir="ltr"`}>` +
      `${mark('lockup__mark')}<span class="lockup__text"><span class="lockup__name">${esc(L.name)}</span><span class="lockup__rule"></span><span class="lockup__base">${esc(L.base)}</span></span></span>`;
  };

  const still = (key, { alt = '', sizes = '100vw', cls = '', lazy = true, prio = false } = {}) => {
    const s = A.stills[key];
    if (!s) return '';
    const srcset = s.widths.map((w) => `${s.base}-${w}.webp ${w}w`).join(', ');
    const mid = s.widths[Math.min(1, s.widths.length - 1)];
    return `<img class="${cls}" src="${s.base}-${mid}.webp" srcset="${srcset}" sizes="${sizes}" width="${s.w}" height="${s.h}" alt="${esc(alt)}" ${lazy ? 'loading="lazy"' : ''} decoding="async"${prio ? ' fetchpriority="high"' : ''}>`;
  };
  const product = (key, alt) => {
    const p = A.products[key];
    if (!p) return '';
    return `<img class="pack__img${p.alpha ? ' pack__img--cut' : ''}" src="${p.base}-450.webp" srcset="${p.base}-450.webp 450w, ${p.base}-900.webp 900w" sizes="(max-width: 720px) 60vw, 26vw" width="${p.w}" height="${p.h}" alt="${esc(alt)}" loading="lazy" decoding="async">`;
  };
  const video = (id, cls, { autoplay = true, loop = true } = {}) => {
    const v = A.video[id];
    if (!v) return '';
    // sources AND the poster are attached by JS when the film comes near the viewport (data-*), so nothing loads
    // up front (a poster attribute is fetched at once, wherever the video sits). Without JavaScript the still
    // beside each film (hero: silk-night; gulf: the poster <img>) is the designed image.
    return `<video class="${cls}" muted playsinline ${loop ? 'loop' : ''} preload="none" data-poster="${v.poster}" width="${v.w}" height="${v.h}" ${v.webm ? `data-webm="${v.webm}"` : ''} ${v.mp4 ? `data-mp4="${v.mp4}"` : ''} ${v.small?.webm ? `data-webm-s="${v.small.webm}"` : ''} ${v.small?.mp4 ? `data-mp4-s="${v.small.mp4}"` : ''} ${autoplay ? 'data-autoplay' : ''} aria-hidden="true" tabindex="-1" disablepictureinpicture></video>`;
  };

  const langLinks = (cls) => `<nav class="langs ${cls}" aria-label="${esc(c.nav.languages_label)}">` +
    [['ar', 'العربية'], ['en', 'EN'], ['fr', 'FR']].map(([l, label]) =>
      `<a href="/${l}/" hreflang="${l}" lang="${l}" data-lang="${l}"${l === lang ? ' aria-current="page"' : ''}>${label}</a>`).join('<span class="langs__sep" aria-hidden="true">·</span>') + '</nav>';

  const beats = ['drop', 'fall', 'fibre', 'range', 'wardrobe', 'gulf', 'house', 'play', 'close'];
  const F = A.frames['drop-fall'];
  const firstScent = c.wardrobe.scents[0];
  const cloth = (kind, w = 1024) => `${A.stills[`cloth-${kind}`].base}-${A.stills[`cloth-${kind}`].widths.includes(w) ? w : A.stills[`cloth-${kind}`].widths.at(-1)}.webp`;
  const reveal = A.video['silk-reveal'];
  // silk-reveal was rejected by the asset step: the house shows the veiled sculpture as a still (slow push-in on
  // scroll) and the rose thread draws the mark over it; the unveiled sculpture (mark-satin) is kept for the play beat,
  // so no image appears twice on the page.
  const houseStill = !reveal && (A.stills['mark-covered'] ? 'mark-covered' : A.stills['mark-satin'] ? 'mark-satin' : null);

  // data the scripts need (kept small; everything else is read from the markup)
  const data = {
    lang, dir,
    frames: { pad: F.pad, l: { count: F.count, ...F.l }, s: { count: F.count, ...F.s } },
    cloth: { linen: cloth('linen'), satin: cloth('satin'), velvet: cloth('velvet'), cotton: cloth('cotton') },
    scents: c.wardrobe.scents.map((s) => ({ id: s.id, ...(scents[s.id] || { tint: '#E9DCC7', cloth: 'linen', ink: 'dark' }) })),
    form: { sending: c.close.form.sending, success: c.close.form.success, error: c.close.form.error, submit: c.close.form.submit },
    materials: ['satin', 'linen', 'thread', 'velvet'],
  };

  // ------------------------------------------------------------------------------------ head
  const head = `<!doctype html>
<html lang="${lang}" dir="${dir}" class="no-js" data-lang="${lang}" style="${markVars(geo)}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>${esc(c.meta.title)}</title>
<meta name="description" content="${esc(c.meta.description)}">
<meta name="robots" content="noindex,nofollow">
<meta name="theme-color" content="#140E0B">
<meta name="color-scheme" content="dark light">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link vite-ignore rel="alternate" hreflang="ar" href="${site}/ar/">
<link vite-ignore rel="alternate" hreflang="en" href="${site}/en/">
<link vite-ignore rel="alternate" hreflang="fr" href="${site}/fr/">
<link vite-ignore rel="alternate" hreflang="x-default" href="${site}/">
<meta property="og:type" content="website">
<meta property="og:site_name" content="${esc(c.meta.site_name || tokens.name.en)}">
<meta property="og:title" content="${esc(c.meta.og_title)}">
<meta property="og:description" content="${esc(c.meta.og_description)}">
${site ? `<meta property="og:url" content="${site}/${lang}/">\n` : ''}<meta property="og:image" content="${site}/assets/og.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="${esc(`${latin.name} · ${arabic.name}`)}">
${['ar', 'en', 'fr'].map((l) => `<meta property="og:locale${l === lang ? '' : ':alternate'}" content="${{ ar: 'ar_AE', en: 'en_GB', fr: 'fr_FR' }[l]}">`).join('\n')}
<meta name="twitter:title" content="${esc(c.meta.og_title)}">
<meta name="twitter:description" content="${esc(c.meta.og_description)}">
<meta name="twitter:image" content="${site}/assets/og.jpg">
<meta name="twitter:card" content="summary_large_image">
${fontPreloads.map((f) => `<link rel="preload" as="font" type="font/woff2" crossorigin href="${f}">`).join('\n')}
<script>
/* before first paint: mark JS as present, honour a remembered language choice, skip the loader on repeat visits */
(function(){var d=document.documentElement,P="${lang}";d.classList.remove("no-js");d.classList.add("js");
try{var c=localStorage.getItem("site-lang"),r=document.referrer,same=r&&r.indexOf(location.origin)===0;
if(c&&c!==P&&/^(ar|en|fr)$/.test(c)&&!same){location.replace("/"+c+"/"+location.hash);return}}catch(e){}
try{if(sessionStorage.getItem("site-seen"))d.classList.add("seen")}catch(e){}
if(window.matchMedia&&matchMedia("(prefers-reduced-motion: reduce)").matches)d.classList.add("reduced");
})();
</script>
<link rel="stylesheet" href="/src/styles/main.css">
</head>`;

  // ------------------------------------------------------------------------------------ chrome
  const sprite = `<svg class="sprite" width="0" height="0" aria-hidden="true" focusable="false"><defs>
<path id="m-upper" d="${paths.upper}"/>
<path id="m-lower" d="${paths.lower}"/>
<path id="m-drop" d="${paths.drop}"/>
</defs></svg>`;

  const loader = `<div class="loader" id="loader" aria-hidden="true">
  <div class="loader__lock">
    <div class="loader__name loader__name--lat" lang="${lang === 'fr' ? 'fr' : 'en'}" dir="ltr"><span class="lockup__name">${esc(latin.name)}</span><span class="lockup__rule"></span><span class="lockup__base">${esc(latin.base)}</span></div>
    ${mark('loader__mark')}
    <div class="loader__name loader__name--ar" lang="ar" dir="rtl"><span class="lockup__name">${esc(arabic.name)}</span><span class="lockup__rule"></span><span class="lockup__base">${esc(arabic.base)}</span></div>
  </div>
</div>`;

  const header = `<header class="head" id="head">
  <a class="head__brand" href="#drop" aria-label="${esc(`${latin.name} · ${arabic.name}`)}">
    ${lockup(isAr ? 'ar' : 'lat', 'head__lockup')}
    <span class="head__other" ${isAr ? `lang="en" dir="ltr"` : 'lang="ar" dir="rtl"'} aria-hidden="true"><span class="head__other-name">${esc(isAr ? latin.name : arabic.name)}</span><span class="head__other-base">${esc(isAr ? latin.base : arabic.base)}</span></span>
  </a>
  <p class="head__tag">${esc(c.nav.tag)}</p>
  ${langLinks('head__langs')}
</header>`;

  const thread = `<nav class="thread" id="thread" aria-label="${esc(c.nav.scroll)}">
  <svg class="thread__svg" aria-hidden="true" focusable="false"><path class="thread__track" d=""/><path class="thread__line" d=""/></svg>
  <ol class="thread__knots">
${beats.map((b, i) => `    <li><a class="thread__knot" href="#${b}" data-i="${i}"><span class="thread__n">${pad2(i + 1)}</span><span class="thread__label">${esc(c.nav.beat_labels[i])}</span></a></li>`).join('\n')}
  </ol>
  <span class="thread__drop" aria-hidden="true"><svg viewBox="${DROP_VB}"><use href="#m-drop"/></svg></span>
  <span class="thread__now" aria-hidden="true"><b>01</b><i>/ 09</i></span>
</nav>`;

  // ------------------------------------------------------------------------------------ beats
  const silk = A.video['silk-flow'];
  const drop = `<section class="beat drop" id="drop" data-beat="0" data-theme="night" aria-labelledby="drop-h">
  <div class="drop__stage">
    <canvas class="drop__canvas" aria-hidden="true"></canvas>
    <div class="drop__s">
      <div class="drop__film" aria-hidden="true">${still('silk-night', { sizes: '(max-width: 720px) 90vw, 50vw', cls: 'drop__poster', lazy: false, prio: true })}</div>
      ${silk ? video('silk-flow', 'drop__video') : ''}
      <svg class="drop__dew" viewBox="${VB}" role="img" aria-label="${esc(altText('mark'))}"><use class="drop__dew-shape" href="#m-drop"/></svg>
    </div>
    <div class="drop__copy">
      <p class="eyebrow">${esc(c.drop.eyebrow)}</p>
      <h1 class="display" id="drop-h" data-split>${emph(c.drop.headline, c.drop.headline_em)}</h1>
      <p class="lede">${bidi(c.drop.sub)}</p>
    </div>
    <a class="drop__cue" href="#fall"><span>${esc(c.drop.cue)}</span><i aria-hidden="true"></i></a>
  </div>
</section>`;

  const fall = `<section class="beat fall" id="fall" data-beat="1" data-theme="night" aria-labelledby="fall-h">
  <div class="fall__stage">
    <img class="fall__poster" src="${F.l.dir}/f_${String(1).padStart(F.pad, '0')}.webp" srcset="${F.s.dir}/f_${String(1).padStart(F.pad, '0')}.webp ${F.s.w}w, ${F.l.dir}/f_${String(1).padStart(F.pad, '0')}.webp ${F.l.w}w" sizes="100vw" width="${F.l.w}" height="${F.l.h}" alt="" loading="lazy" decoding="async">
    <canvas class="fall__canvas" aria-hidden="true"></canvas>
    <div class="fall__shade" aria-hidden="true"></div>
    <h2 class="vh" id="fall-h">${esc(c.nav.beat_labels[1])}</h2>
    <ol class="fall__lines">
${c.fall.lines.map((l, i) => `      <li class="fall__line" data-i="${i}"><span>${esc(tie(l))}</span></li>`).join('\n')}
    </ol>
    <p class="fall__caption">${esc(c.fall.caption)}</p>
  </div>
</section>`;

  const fibre = `<section class="beat fibre" id="fibre" data-beat="2" data-theme="night" aria-labelledby="fibre-h">
  <div class="fibre__stage">
    <div class="fibre__still" aria-hidden="true">${still('weave-macro', { sizes: '100vw', alt: '' })}</div>
    <canvas class="fibre__canvas" role="img" aria-label="${esc(altText('weave'))}"></canvas>
    <div class="fibre__shade" aria-hidden="true"></div>
    <div class="fibre__dawn" aria-hidden="true"></div>
    <div class="fibre__copy">
      <p class="eyebrow">${esc(c.fibre.eyebrow)}</p>
      <h2 class="title" id="fibre-h" data-split>${emph(c.fibre.headline, c.fibre.headline_em)}</h2>
      <div class="fibre__swap">
        <p class="body">${esc(c.fibre.body)}</p>
        <ol class="fibre__claims">
${c.fibre.claims.map((k, i) => `          <li class="claim"><span class="claim__n">${pad2(i + 1)}</span><span class="claim__label">${bidi(k.label)}</span><span class="claim__note">${bidi(k.note)}</span></li>`).join('\n')}
        </ol>
      </div>
    </div>
  </div>
</section>`;

  const packKeys = ['wash', 'mist', 'dose'];          // see PRODUCTS in scripts/sync-assets.mjs
  const companionKeys = ['sachet', 'gift'];
  const range = `<section class="beat range" id="range" data-beat="3" data-theme="day" aria-labelledby="range-h">
  <div class="range__stage">
    <div class="range__bg" aria-hidden="true">${still('linen-day', { sizes: '140vw', alt: '' })}</div>
    <div class="range__track">
      <div class="range__panel range__intro">
        <p class="eyebrow">${bidi(c.range.eyebrow)}</p>
        <h2 class="title" id="range-h" data-split>${emph(c.range.headline, c.range.headline_em)}</h2>
        <p class="body">${esc(c.range.intro)}</p>
        <span class="range__arrow" aria-hidden="true"></span>
      </div>
${c.range.gestures.map((g, i) => `      <article class="range__panel gesture" data-i="${i}">
        <div class="pack pack--arch"><span class="pack__num" aria-hidden="true">${esc(g.number)}</span>${product(packKeys[i], altText(`product_${packKeys[i]}`))}</div>
        <div class="gesture__text">
          <p class="gesture__kicker"><span class="gesture__n">${esc(g.number)}</span><span class="gesture__rule" aria-hidden="true"></span></p>
          <h3 class="gesture__name">${esc(tie(g.name))}</h3>
          <p class="gesture__product"><span lang="fr" dir="ltr">${esc(g.product)}</span><span class="gesture__size"${/ml$/i.test(g.size) ? ' dir="ltr"' : ''}>${esc(g.size)}</span></p>
          <p class="body">${esc(g.body)}</p>
          <p class="gesture__detail">${esc(g.detail)}</p>
        </div>
      </article>`).join('\n')}
      <div class="range__panel companions">
        <h3 class="companions__title">${esc(tie(c.range.companions_title))}</h3>
        <div class="companions__pair">
${c.range.companions.map((k, i) => `          <article class="companion">
            <div class="pack pack--small">${product(companionKeys[i], altText(`product_${companionKeys[i]}`))}</div>
            <p class="gesture__product"><span lang="fr" dir="ltr">${esc(k.product)}</span><span class="gesture__size"${/ml$/i.test(k.size) ? ' dir="ltr"' : ''}>${esc(k.size)}</span></p>
            <p class="body">${esc(k.body)}</p>
          </article>`).join('\n')}
        </div>
        <p class="range__credit">${esc(c.range.photo_credit)}</p>
      </div>
    </div>
    <div class="range__meter" aria-hidden="true"><i></i></div>
  </div>
</section>`;

  const s0 = data.scents[0];
  const wardrobe = `<section class="beat wardrobe" id="wardrobe" data-beat="4" data-theme="day" aria-labelledby="wardrobe-h">
  <div class="wardrobe__inner">
    <header class="wardrobe__head">
      <p class="eyebrow" data-reveal>${esc(c.wardrobe.eyebrow)}</p>
      <h2 class="title" id="wardrobe-h" data-split>${emph(c.wardrobe.headline, c.wardrobe.headline_em)}</h2>
      <p class="body" data-reveal>${esc(c.wardrobe.intro)}</p>
    </header>
    <div class="wardrobe__figure">
      <div class="wardrobe__s" style="--tint:${s0.tint};--tex:url('${cloth(s0.cloth, 1024)}')">
        <div class="wardrobe__cloth" aria-hidden="true"></div>
        <canvas class="wardrobe__canvas" aria-hidden="true"></canvas>
        <svg class="wardrobe__drop" viewBox="${VB}" aria-hidden="true"><use href="#m-drop"/></svg>
      </div>
      <div class="wardrobe__label" aria-live="polite">
        <p class="wardrobe__count" dir="ltr"><b>01</b> / ${pad2(c.wardrobe.scents.length)}</p>
        <p class="wardrobe__name" lang="fr" dir="ltr"><span>${esc(firstScent.name)}</span></p>
        <p class="wardrobe__mood"><span>${esc(firstScent.mood)}</span></p>
      </div>
    </div>
    <div class="wardrobe__side">
      <p class="wardrobe__hint">${esc(c.wardrobe.hint)}</p>
      <ul class="wardrobe__rail" role="list">
${c.wardrobe.scents.map((s, i) => {
    const d = data.scents[i];
    return `        <li><button type="button" class="swatch${i === 0 ? ' is-on' : ''}" data-i="${i}" data-id="${esc(s.id)}" data-mood="${esc(s.mood)}" aria-pressed="${i === 0 ? 'true' : 'false'}" style="--tint:${d.tint};--tex:url('${cloth(d.cloth, 256)}')"><span class="swatch__cloth" aria-hidden="true"></span><span class="swatch__name" lang="fr" dir="ltr">${esc(s.name)}</span><span class="vh"> — ${esc(s.mood)}</span></button></li>`;
  }).join('\n')}
      </ul>
      <p class="wardrobe__note">${esc(c.wardrobe.mood_note)}</p>
    </div>
  </div>
</section>`;

  const chapterKeys = { thobe: ['thobe-l', 'thobe-p', 'thobe'], abaya: ['abaya-l', 'abaya-p', 'abaya'], majlis: ['majlis', null, 'majlis'], 'guest-bed': ['guest-bed', null, 'guest_bed'] };
  const chapterMedia = (id) => {
    const [l, p, altKey] = chapterKeys[id] || [id, null, id];
    const L = A.stills[l], P = p && A.stills[p];
    if (!L) return '';
    const srcL = L.widths.map((w) => `${L.base}-${w}.webp ${w}w`).join(', ');
    const srcP = P ? P.widths.map((w) => `${P.base}-${w}.webp ${w}w`).join(', ') : '';
    return `<picture>${P ? `<source media="(max-aspect-ratio: 1/1)" srcset="${srcP}" sizes="100vw" width="${P.w}" height="${P.h}">` : ''}<img src="${L.base}-${L.widths[Math.min(1, L.widths.length - 1)]}.webp" srcset="${srcL}" sizes="100vw" width="${L.w}" height="${L.h}" alt="${esc(altText(altKey))}" loading="lazy" decoding="async"></picture>`;
  };
  const gulf = `<section class="beat gulf" id="gulf" data-beat="5" data-theme="dusk" aria-labelledby="gulf-h">
  <div class="gulf__stage">
    <article class="chapter chapter--intro" data-ch="0" data-theme="day">
      <div class="chapter__media" aria-hidden="true">${A.video['linen-breeze'] ? `<img class="chapter__poster" src="${A.video['linen-breeze'].poster}" width="${A.video['linen-breeze'].w}" height="${A.video['linen-breeze'].h}" alt="" loading="lazy" decoding="async">${video('linen-breeze', 'chapter__video')}` : still('linen-day', { alt: '' })}</div>
      <div class="chapter__veil" aria-hidden="true"></div>
      <div class="chapter__text chapter__text--intro">
        <p class="eyebrow">${esc(c.gulf.eyebrow)}</p>
        <h2 class="title" id="gulf-h" data-split>${emph(c.gulf.headline, c.gulf.headline_em)}</h2>
        <p class="body">${esc(c.gulf.intro)}</p>
      </div>
    </article>
${c.gulf.chapters.map((ch, i) => `    <article class="chapter chapter--${esc(ch.id)}" data-ch="${i + 1}">
      <div class="chapter__media">${chapterMedia(ch.id)}</div>
      <div class="chapter__veil" aria-hidden="true"></div>
      <div class="chapter__text">
        <p class="chapter__n" dir="ltr"><b>${pad2(i + 1)}</b><i aria-hidden="true"></i>${pad2(c.gulf.chapters.length)}</p>
        <h3 class="chapter__title">${esc(tie(ch.title))}</h3>
        <p class="chapter__body">${esc(ch.body)}</p>
      </div>
    </article>`).join('\n')}
    <div class="gulf__sheen" aria-hidden="true"></div>
  </div>
</section>`;

  const house = `<section class="beat house" id="house" data-beat="6" data-theme="night" aria-labelledby="house-h">
  <div class="house__inner">
    <div class="house__head">
      <p class="eyebrow" data-reveal>${esc(c.house.eyebrow)}</p>
      <h2 class="title" id="house-h" data-split>${emph(c.house.headline, c.house.headline_em)}</h2>
      <p class="body house__intro" data-reveal>${esc(c.house.intro)}</p>
    </div>
    <div class="house__visual${reveal || houseStill ? ' house__visual--film' : ''}" aria-hidden="true">
      ${reveal ? `<div class="house__arch"><img class="house__poster" src="${reveal.poster}" width="${reveal.w}" height="${reveal.h}" alt="" loading="lazy" decoding="async">${video('silk-reveal', 'house__video', { loop: false })}</div>`
        : houseStill ? `<div class="house__arch house__arch--still">${still(houseStill, { sizes: '(max-width: 900px) 60vw, 24rem', cls: 'house__img' })}</div>` : ''}
      <svg class="house__outline" viewBox="${VB}"><use class="house__line house__line--u" href="#m-upper" pathLength="1"/><use class="house__line house__line--l" href="#m-lower" pathLength="1"/><use class="house__dropline" href="#m-drop"/></svg>
    </div>
    <ol class="house__pillars">
${c.house.pillars.map((p, i) => `      <li class="pillar" data-reveal><span class="pillar__n">${pad2(i + 1)}</span><h3 class="pillar__title">${esc(tie(p.title))}</h3><p class="pillar__body">${esc(p.body)}</p></li>`).join('\n')}
    </ol>
    <p class="house__note" data-reveal>${esc(tie(c.house.note))}</p>
  </div>
</section>`;

  const matIds = data.materials;
  const appliedKeys = [['mark-embroidered', 'mark_embroidered'], ['mark-jacquard', 'mark_jacquard'], ['mark-satin', 'mark_satin']];
  const lockLat = `/assets/brand/lockup-${lang === 'fr' ? 'fr' : 'en'}-horizontal-ivory.svg`;
  // intrinsic sizes of the outlined lockups, read from their viewBox by sync-assets (no layout shift)
  const wh = (src) => { const d = (A.lockupDims || {})[src.split('/').pop()] || [2000, 540]; return `width="${d[0]}" height="${d[1]}"`; };
  const play = `<section class="beat play" id="play" data-beat="7" data-theme="night" aria-labelledby="play-h">
  <div class="play__inner">
    <div class="play__head">
      <p class="eyebrow" data-reveal>${esc(c.play.eyebrow)}</p>
      <h2 class="title" id="play-h" data-split>${emph(c.play.headline, c.play.headline_em)}</h2>
      <p class="body" data-reveal>${esc(c.play.intro)}</p>
    </div>
    <div class="play__stage">
      <canvas class="play__canvas" role="img" aria-label="${esc(altText('mark'))}"></canvas>
      <div class="play__fallback">${mark('play__mark', { label: altText('mark') })}</div>
      <p class="play__hints" aria-hidden="true"><span class="play__hint play__hint--drag">${esc(c.play.hint_drag)}</span><span class="play__hint play__hint--drop">${esc(c.play.hint_drop)}</span></p>
      <div class="play__controls">
        <div class="play__group" role="group" aria-label="${esc(c.play.materials_label)}">
          <span class="play__grouplabel">${esc(c.play.materials_label)}</span>
${c.play.materials.map((m, i) => `          <button type="button" class="chip${i === 0 ? ' is-on' : ''}" data-mat="${matIds[i]}" aria-pressed="${i === 0}">${esc(m)}</button>`).join('\n')}
        </div>
        <div class="play__group" role="group" aria-label="${esc(c.play.modes_label)}">
          <span class="play__grouplabel">${esc(c.play.modes_label)}</span>
${c.play.modes.map((m, i) => `          <button type="button" class="chip${i === 0 ? ' is-on' : ''}" data-mode="${['mark', 'pattern'][i]}" aria-pressed="${i === 0}">${esc(m)}</button>`).join('\n')}
          <button type="button" class="chip chip--drop" data-drop>${esc(c.play.hint_drop)}</button>
        </div>
      </div>
    </div>
    <div class="play__identity" data-reveal>
      <img class="play__lockup play__lockup--lat" src="${lockLat}" ${wh(lockLat)} alt="${esc(`${latin.name} — ${latin.base}`)}" loading="lazy" decoding="async">
      <span class="play__identity-rule" aria-hidden="true"></span>
      <img class="play__lockup play__lockup--ar" src="/assets/brand/lockup-ar-horizontal-ivory.svg" ${wh('lockup-ar-horizontal-ivory.svg')} alt="${esc(`${arabic.name} — ${arabic.base}`)}" loading="lazy" decoding="async">
    </div>
    <div class="play__applied">
      <h3 class="play__applied-title" data-reveal>${esc(c.play.applied_title)}</h3>
      <ul class="applied" role="list">
${appliedKeys.map(([k, a], i) => `        <li class="applied__item" data-reveal><figure>${still(k, { alt: altText(a), sizes: '(max-width: 720px) 80vw, 30vw', cls: 'applied__img' })}<figcaption><span class="applied__n">${pad2(i + 1)}</span>${esc(c.play.applied[i])}</figcaption></figure></li>`).join('\n')}
      </ul>
    </div>
  </div>
</section>`;

  const f = c.close.form;
  const close = `<section class="beat close" id="close" data-beat="8" data-theme="night" aria-labelledby="close-h">
  <div class="close__inner">
    <div class="close__markwrap" aria-hidden="true">${mark('close__mark')}</div>
    <h2 class="title close__title" id="close-h" data-split>${emph(c.close.headline, c.close.headline_em)}</h2>
    <p class="body close__body" data-reveal>${esc(c.close.body)}</p>
    <form class="form" name="${FORM}" method="POST" action="/${lang}/" data-netlify="true" netlify-honeypot="bot-field" data-reveal>
      <input type="hidden" name="form-name" value="${FORM}">
      <input type="hidden" name="language" value="${lang}">
      <p class="form__trap"><label>Do not fill this in: <input name="bot-field" tabindex="-1" autocomplete="off"></label></p>
      <p class="field"><label for="f-name">${esc(f.name)}</label><input id="f-name" name="name" type="text" autocomplete="name" required></p>
      <p class="field"><label for="f-email">${esc(f.email)}</label><input id="f-email" name="email" type="email" autocomplete="email" required dir="ltr"></p>
      <p class="field field--wide"><label for="f-message">${esc(f.message)}</label><textarea id="f-message" name="message" rows="3" required></textarea></p>
      <p class="form__row"><button class="btn" type="submit"><span class="btn__label">${esc(f.submit)}</span><svg class="btn__drop" viewBox="${DROP_VB}" aria-hidden="true"><use href="#m-drop"/></svg></button><span class="form__status" role="status" aria-live="polite"></span></p>
    </form>
  </div>
</section>`;

  const footer = `<footer class="foot" data-theme="night">
  <div class="foot__logo">
    ${lang === 'fr'
      // the outlined bilingual lockup carries the English baseline; French pages pair the French and Arabic lockups
      ? `<div class="foot__pair"><img src="${lockLat}" ${wh(lockLat)} alt="${esc(`${latin.name} — ${latin.base}`)}" loading="lazy" decoding="async"><span class="foot__pair-rule" aria-hidden="true"></span><img src="/assets/brand/lockup-ar-horizontal-ivory.svg" ${wh('lockup-ar-horizontal-ivory.svg')} alt="${esc(`${arabic.name} — ${arabic.base}`)}" loading="lazy" decoding="async"></div>`
      : `<picture><source media="(max-width: 720px)" srcset="/assets/brand/lockup-bilingual-stacked-ivory.svg" ${wh('lockup-bilingual-stacked-ivory.svg')}><img src="/assets/brand/lockup-bilingual-horizontal-ivory.svg" ${wh('lockup-bilingual-horizontal-ivory.svg')} alt="${esc(`${latin.name} — ${tokens.baseline.en} · ${arabic.name} — ${arabic.base}`)}" loading="lazy" decoding="async"></picture>`}
  </div>
  <p class="foot__concept">${bidi(c.footer.concept)}</p>
  <div class="foot__row">
    <p class="foot__rights">${esc(c.footer.rights)}</p>
    ${langLinks('foot__langs')}
    <a class="foot__top" href="#drop">${esc(c.footer.top)}<i aria-hidden="true"></i></a>
  </div>
</footer>`;

  return `${head}
<body>
<a class="skip" href="#main">${esc(c.nav.skip)}</a>
${sprite}
${loader}
${header}
${thread}
<main id="main">
${drop}
${fall}
${fibre}
${range}
${wardrobe}
${gulf}
${house}
${play}
${close}
</main>
${footer}
<div class="grain" aria-hidden="true"></div>
<div class="pointer" id="pointer" aria-hidden="true"><svg viewBox="${DROP_VB}"><use href="#m-drop"/></svg></div>
<script type="application/json" id="site-data">${JSON.stringify(data).replace(/</g, '\\u003c')}</script>
<script type="module" src="/src/main.js"></script>
</body>
</html>
`;
}
