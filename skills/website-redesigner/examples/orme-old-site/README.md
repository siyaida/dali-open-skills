# Orme Construction: the "old site" fixture

A deliberately dated static site for the fictional Orme Construction, used to try the whole
workflow without touching anyone's real website.

What is wrong with it, on purpose:

- No `lang` on any page, missing alt text, low-contrast grey text, "CLICK HERE" links
- `.html` URLs that the new site replaces (`/services.html`, `/realisations.html`, ...)
- An empty meta description on `about-us.html`
- A news page reachable only from `sitemap.xml`
- `LocalBusiness` JSON-LD on the home page that must survive the redesign
- A contact form posting to a `contact.php` that no static host will run
- `robots.txt` with `Disallow: /admin/` and `Crawl-delay: 1`, so the crawl has a rule to obey

Serve it locally (the sitemap lists `http://localhost:8080/` URLs, so keep that port):

```bash
npx http-server path/to/orme-old-site -p 8080 -c-1
```

Then follow `../orme-construction.md`. All images are simple SVG drawings made for this
fixture; the crawl still lists them as `rights=UNKNOWN`, as it would on a real site.
