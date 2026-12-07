# Deploying to Netlify

Read this before any deploy, when setting up forms, redirects, headers or functions, or when a
deploy goes to the wrong place or fails to authenticate.

Deploying is optional and outward-facing. Ask before each step that publishes anything, show
the exact command, and never deploy without a yes. Checked against netlify-cli 27.23.0 on
2026-12-07.

## Two ways to deploy

| Way | When | Notes |
|---|---|---|
| **Git-connected** (Netlify builds from the repo) | The owner's team keeps the site | Netlify reads `netlify.toml`: `command = "npm run build"`, `publish = "dist"`, `NODE_VERSION = "24"` |
| **CLI upload** of a local build | A preview for the owner, or no repo yet | Build locally, check, upload `dist/` only |

## CLI upload, step by step

```bash
# 0. Who am I logged in as, and which site is this folder linked to?
npx -p netlify-cli@27 netlify status

# 1. Check what would be uploaded. Fix every FAIL.
node "${CLAUDE_SKILL_DIR}/scripts/predeploy-check.mjs" --dir site/dist

# 2. Draft deploy (ask first). Not on the main URL, but anyone with the link can open it.
npx -p netlify-cli@27 netlify deploy --dir site/dist --site <site-name-or-id> --no-build --json -m "redesign preview"

# 3. Production (ask again, after the owner has looked at the draft).
npx -p netlify-cli@27 netlify deploy --dir site/dist --site <site-name-or-id> --no-build --prod -m "redesign launch"
```

- `--dir` and `--site` every time. A working folder can be linked to a different site
  (a `.netlify/state.json` in it or in a parent folder); without `--site` the upload goes there.
- `--no-build` because the build already ran and was checked. Without it, the CLI runs the
  build command first.
- With `--json`, read `site_name` and `deploy_url` from the output and confirm they are the
  site you meant before telling anyone the URL.
- Creating a new site (`netlify sites:create`) is also an outward step: ask first, and let the
  owner choose the team and name.

## Gotchas

- **The CLI uploads the whole folder you point it at and ignores `.gitignore`.** Deploying
  the project root publishes `.env`, source, `node_modules` and the `redesign/` evidence.
  Only ever deploy the build output, after `predeploy-check.mjs`.
- **If something private went out**, deploying again does not remove the old deploy: every
  deploy keeps its own permanent URL. Delete the exposed deploy (ask first):
  `npx -p netlify-cli@27 netlify api deleteDeploy --data '{"deploy_id":"<id>"}'`, then rotate
  any secret it contained.
- **"Your session has expired" right after a fresh login** usually means an old
  `NETLIFY_AUTH_TOKEN` in the environment is overriding the login. Check with
  `env -u NETLIFY_AUTH_TOKEN npx -p netlify-cli@27 netlify status` (bash) and remove the stale
  variable from the shell profile or CI settings.
- **Tokens come from the environment** (`NETLIFY_AUTH_TOKEN`) or `netlify login`, never from a
  file in the project and not from `--auth` on the command line (it lands in shell history).
- **Forms collect nothing on a new site** until form detection is enabled: Netlify turned it off
  by default for new sites in 2023. Enable it in the Netlify UI (Forms, then Enable form
  detection), then deploy again so the forms are registered.

## Forms

The template's contact page uses a Netlify form, so no function or third-party service is
needed:

```html
<form name="contact" method="POST" action="/contact/thanks/" data-netlify="true" netlify-honeypot="company-website">
  <input type="hidden" name="form-name" value="contact" />
  <p class="hidden" aria-hidden="true"><label>Leave this empty <input name="company-website" tabindex="-1" autocomplete="off" /></label></p>
  <!-- labelled fields with autocomplete -->
</form>
```

- The form must exist in the static HTML at deploy time. A form rendered only by JavaScript
  needs a hidden static copy with the same `name` and fields.
- The `form-name` hidden input is required when submitting with `fetch` (as
  `application/x-www-form-urlencoded` to the page's own path).
- Notifications (email, webhook) are set in the Netlify UI, not in code.
- The thank-you page is `noindex` and left out of the sitemap.

## Redirects

Old URLs go in `public/_redirects` (Astro copies it to `dist/`). One rule per line:

```
/services.html            /services/     301
/realisations.html        /projects/     301
/news/*                   /projects/     301
```

- Rules are read top to bottom; the first match wins. Put specific rules before wildcards.
- A rule does not apply when a file exists at the old path ("shadowing"). Add `!` to force it
  (`301!`), or remove the old file.
- Use 301 for permanent moves. Do not redirect everything to the home page; send each old URL
  to its closest new page, and let truly gone pages return 404 or 410.
- Domain-level redirects (www to apex, old domain to new) are set when the owner connects
  the domain. Changing DNS is the owner's call: never change it without an explicit yes.
- Check the result after a draft deploy: `curl -sI https://<draft-url>/services.html` should
  show `301` and the new `location`.

## Headers

The template's `netlify.toml` sets `X-Content-Type-Options`, `Referrer-Policy`,
`Permissions-Policy`, `X-Frame-Options` and a Content Security Policy that allows only the
site's own origin. Adding analytics, a map, embedded video or third-party fonts means adding
their origins to the matching CSP directive; test the draft with the browser console open.
Files in `/_astro/` are fingerprinted, so they get a one-year immutable cache.

## Functions (only when a form is not enough)

```js
// netlify/functions/quote.mjs
export default async (req) => {
  if (req.method !== 'POST') return new Response('Method not allowed', { status: 405 })
  const data = await req.formData()
  if (!data.get('email')) return Response.json({ error: 'Email is required' }, { status: 400 })
  const key = Netlify.env.get('CRM_API_KEY') // set in the Netlify UI, never in the repo
  // ... send to the owner's system ...
  return Response.json({ ok: true })
}
export const config = { path: '/api/quote' }
```

- `@netlify/functions` (6.1.2 on 2026-12-07) provides the types; the code above needs no import.
- Secrets are set as environment variables in the Netlify UI or with
  `netlify env:set` (ask first; it writes to the owner's account).
- Check current execution and payload limits in the Netlify docs before relying on long tasks.

## Sources

- Netlify CLI deploy command reference: https://cli.netlify.com/commands/deploy/
- File-based configuration: https://docs.netlify.com/build/configure-builds/file-based-configuration/
- Redirects: https://docs.netlify.com/manage/routing/redirects/overview/
- Shadowing and forced rules: https://docs.netlify.com/manage/routing/redirects/rewrites-proxies/
- Forms setup: https://docs.netlify.com/manage/forms/setup/
- Functions: https://docs.netlify.com/build/functions/overview/
