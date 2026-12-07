# SEO preservation

Read this when planning the URL map, writing redirects, checking metadata and structured data,
or preparing launch day. A redesign that drops URLs or metadata can lose search traffic for
months; most of that loss is avoidable.

## The rule

Every URL the old site had, in the crawl or the sitemap, ends in one of three states:

| State | When | How |
|---|---|---|
| **Kept** | The page still exists with the same purpose | Same path. A trailing-slash change alone is fine on Netlify (it normalises it), but pick one form and use it in canonicals, links and the sitemap. |
| **Moved** | Merged, renamed or restructured | A 301 to the closest new page, not the home page. |
| **Gone** | No equivalent, and the owner agrees | 404 or 410. Better than a misleading redirect. |

`seo-diff.mjs` fails (exit 1) if any old URL has no new page and no mapping.

## The URL map

`url-map.csv`, header row, then one `old,new` pair per line. Paths or full URLs both work.

```csv
old,new
/services.html,/services/
/realisations.html,/projects/
/about-us.html,/
/news/2019-new-depot.html,/projects/
```

The scripts match paths loosely (`/services.html`, `/services` and `/services/` are the same
page), so list only the pairs whose meaning changes. The same file drives the "after"
screenshots, Lighthouse runs and the evidence pairing.

Before mapping, ask the owner for the top pages by traffic and by backlinks (from their
analytics and search console). Those must be kept or mapped precisely.

## Per-page checks

`seo-diff.mjs` checks each new page that an old URL lands on:

| Check | Why |
|---|---|
| `<title>` present; changes listed | Titles drive the search result; changes are allowed but deliberate |
| Meta description present; changes listed | Same |
| Exactly one H1 | Clear topic; also an accessibility check |
| Canonical present | Points to itself, absolute, with the chosen trailing-slash form |
| No `noindex` | A leftover `noindex` from a staging build removes the site from search. This fails the check. |
| `<html lang>` | Language targeting and accessibility |
| JSON-LD types kept | Lost structured data loses rich results. A more specific subtype (`LocalBusiness` to `GeneralContractor`) counts as kept; still check its required fields. |

Also check by hand: Open Graph tags (`og:title`, `og:description`, `og:image` with an image you
have rights to), `hreflang` alternates on multilingual sites, and that internal links point to
the new URLs directly rather than through redirects.

## Structured data

- Carry over every JSON-LD block the old site had, updated for the new URLs.
- Typical set for a business site: `Organization` or a `LocalBusiness` subtype on the home page
  (name, url, logo, address, telephone, `areaServed`), `BreadcrumbList` on inner pages,
  `Service`, `Product`, `Article` or `FAQPage` where the content really is that.
- Only mark up what is visible on the page. Never add reviews or ratings that are not shown
  and verifiable.
- Validate with the Schema Markup Validator (validator.schema.org) and Google's Rich Results
  Test on the draft deploy.

## Sitemap and robots

- `@astrojs/sitemap` writes `sitemap-index.xml`; the template filters out the thank-you page.
  Only canonical, indexable, 200-status URLs belong in it.
- `public/robots.txt` points to the sitemap. Do not copy a staging `Disallow: /` to production.
- Keep the old sitemap URL working (redirect `/sitemap.xml` to the new index if the name
  changed), since search consoles may still fetch it.

## Launch day

1. Deploy, then fetch a sample of old URLs and confirm each returns 301 to the right page:
   `curl -sI https://www.site.example/services.html`.
2. Fetch a sample of new URLs and confirm 200, the right canonical, and no `noindex`.
3. Submit the new sitemap in the owner's search console; use the change-of-address tool only if
   the domain changed.
4. Keep the redirects for at least a year; in practice, keep them.
5. Compare search traffic and indexed pages weekly for the first month. A dip of a few days is
   normal; a lasting drop on specific pages usually traces to a missing or wrong redirect.

## Sources

- Site moves with URL changes (Google Search Central): https://developers.google.com/search/docs/crawling-indexing/site-move-with-url-changes
- Netlify redirects: https://docs.netlify.com/manage/routing/redirects/overview/
- schema.org types: https://schema.org/LocalBusiness
