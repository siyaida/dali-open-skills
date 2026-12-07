# Deploy to Netlify — optional, behind a confirmation gate

Read this when the user has asked for a live URL. Never deploy because the build finished.

## The gate

Before the first command that touches Netlify, tell the user, in one message, and wait for a yes:

- what will be uploaded: **only `site/dist/`** (list its size and file count),
- to which team and under which site name (new site or an existing site ID),
- whether the page is in **pitch mode** (noindex + the "concept preview" footer line) or a launch,
- the URL it will get, and whether a custom domain will be attached.

Ask again before attaching a custom domain, and before deleting any deploy.

## Steps

Flags checked against the Netlify CLI docs (cli.netlify.com, Dec 2026; latest `netlify-cli` on npm 27.23.0).

1. **Clear a stale token first.** A leftover `NETLIFY_AUTH_TOKEN` in the environment overrides the stored
   login; the symptom is "Your session has expired" right after a good login, or `netlify login` answering
   "Already logged in via process.env". Prefix every Netlify call with `env -u NETLIFY_AUTH_TOKEN` (or
   `unset NETLIFY_AUTH_TOKEN` at the top of the shell call). The user logs in with
   `env -u NETLIFY_AUTH_TOKEN netlify login` in their own terminal.
2. **Create the site without linking the folder:**
   `netlify sites:create --name <slug> --account-slug <team> --disable-linking`. Note the site ID.
3. **Build:** `SITE_URL=https://<host> npm run build` in `site/`. `SITE_URL` makes `og:image`, `og:url` and
   `hreflang` absolute; rebuild whenever the domain changes.
4. **Deploy the built folder only, to a named site:**
   `netlify deploy --prod --site <site-id> --dir dist --no-build --message "<what changed>"`, run from
   `site/` so `site/netlify.toml` is the config.
   - Never `--dir .` and never the project root: the CLI uploads every file in the folder and ignores
     `.gitignore`. Scratch screenshots, `.env` files and notes would go live, and old deploys keep serving
     them at their unique deploy URLs until those deploys are deleted.
   - Always `--site <id>`. A parent folder linked to another site (a `.netlify/state.json` higher up) would
     otherwise receive this deploy.
   - Keep a `netlify.toml` in the folder you deploy from and pass `--no-build`: from a nested repo the CLI
     can pick up a parent's `netlify.toml`, run its build and apply its redirects. Read the
     "Configuration path" line in the output.
5. **Forms:** new sites have form detection off. Turn it on with
   `netlify api updateSite --data '{"site_id":"<id>","body":{"processing_settings":{"ignore_html_forms":false}}}'`,
   redeploy, then confirm with `netlify api listSiteForms --data '{"site_id":"<id>"}'` and one test post
   clearly labelled as a test.
6. **Verify on the live URL, not on the "Deployed to" line:** every language returns 200; `/` redirects by
   `Accept-Language` (`curl -sI -H "Accept-Language: fr" https://<host>/`); the security headers and
   `X-Robots-Tag` are there; the form posts; a real-browser load has a clean console.
7. **Custom subdomain** (after asking): `netlify api updateSite` with `custom_domain`. When the zone is on
   Netlify DNS in the same team, the record is created by itself. Then `force_ssl: true`, rebuild with the
   new `SITE_URL`, redeploy, verify again.

## Pitch mode

For a page that pitches to someone who has not agreed to anything yet:

- `<meta name="robots" content="noindex,nofollow">` on every page and `X-Robots-Tag: noindex, nofollow` in
  `netlify.toml` (the example ships both),
- one calm "concept preview" disclosure line in the footer of every language,
- conditional voice for anything that does not exist yet, the maker's claims attributed.

For a launch: remove the robots meta and header, add a canonical link, and say so in the report.

## What not to do

- No git repository, push or commit unless the user asks; if they do, the repository is private unless
  they say otherwise.
- Do not reuse a site ID from another project, and do not change a site you did not create in this run.
