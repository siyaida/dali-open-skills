# The gated delivery hub

Read this when the user asks to publish the pack, or when you change the gate, the hub page or a deploy.

One private URL for the client: a sign-in screen with both logos (the studio's and the client's), then one
page where every deliverable can be watched, read or browsed. The website the pipeline built is served from
`/website/` on the same deploy, behind the same gate. The template is `template/hub/`; its own README lists
every file.

## Two levels: preview and hand-over

The link often goes out before a contract is signed, so the first code opens a preview where nothing
downloads, and a second code opens the files.

| Level | Code (environment variable at build time) | Opens |
|---|---|---|
| View | `HUB_VIEW_CODE` (required) | The hub page, `/profile/<lang>/` readers (PDF pages as pictures), 1280 px previews in an in-page lightbox, web video with download controls off, `/website/` with its PDF links pointed at the reader. |
| Download | `HUB_DOWNLOAD_CODE` (optional) | `/downloads/` with every file: masters, PDFs, vector logo, zips, captions, documents. Entered at the first sign-in, it opens both levels. Without it, downloads stay locked for everyone. |

- **The codes never reach the server as text.** `build.py` reads them from the environment (or a gitignored
  `09-hub/.env`), lowercases them, and writes `netlify/gate-config.js` with salted PBKDF2-SHA256 hashes
  (20,000 iterations by default; Netlify gives an edge function 50 ms of CPU per request). The salt lives
  in `09-hub/.gate-salt`, so rebuilding with the same codes keeps everyone signed in; `--new-salt` signs
  everyone out. Codes are at least 8 characters; four random words work well. Give them to the user in
  chat only, never in a file, a commit or a README.
- **Changing a code** = set the new value, rebuild, redeploy. Everyone who used the old code is signed out.

## How the gate works

`gate/gate.js`, deployed as a Netlify Edge Function on `/*`:

- Everything is behind the view level except `/_gate/*`: the two sign-in pages, the stylesheet, two scripts,
  raster logos and fonts. Keep only those there (the build refuses other file types).
- `POST /_gate/login` hashes the submitted code with the stored salt and compares it with both hashes. A
  miss waits 800 ms. A hit sets `hub_pass` (and `hub_dl` for the download code): `HttpOnly; Secure;
  SameSite=Lax`, 30 days, value = HMAC of a fixed label keyed by the stored hash. Forged cookies fail.
- Pages redirect to `/_gate/?next=…`; other requests answer 401. `next` must be a same-site path outside
  `/_gate`.
- View level: `/downloads/` and the locked extensions (pdf, zip, mov, srt, blend, psd, ai, eps) answer 403
  (pages are sent to the download-code page). Pictures and video outside `/downloads/` are served only when
  `Sec-Fetch-Dest` is `image`, `video`, `audio`, `track` or `style`: opened as a document they redirect to
  `/`, fetched by a script they get 403. A request with no `Sec-Fetch-Dest` (an old browser) passes.
  `/media/*` is `Cache-Control: private, no-cache` with `Vary: Sec-Fetch-Dest`, otherwise a cached picture
  opens from the browser cache without asking the gate.
- Signed-in requests fall through to the static file, so range requests (video seeking) work.
- No view hash in the config: every request gets 503. The site fails closed.

The same logic ports to any edge runtime with Web Crypto (Cloudflare Workers, Deno Deploy, Vercel Edge):
the function takes a `Request` and returns a `Response`, or nothing to continue to the static file.

**Say the limit honestly.** Whatever plays or shows in a browser can be screen-recorded or pulled from
developer tools. The view level only ever serves reduced screen copies; a burned-in watermark is the next
step if that matters.

## Design rules that held up

- **Two brands, each in its own colourway.** The client's logo sits on the client's own dark field (the
  "stage"), the studio's logo on the page chrome. Never recolour either to match the other.
- **Light by default** with a remembered dark switch, and one accent.
- **Every language is in the HTML** (`<span class="l-xx">`), and the page shows one. Interface text for
  English, French and Arabic is built in; add others under `strings` in `hub.config.json`. Never put a
  multi-language span inside an attribute such as `alt`.
- **Each deliverable gets a number, one sentence, a player or preview, and a file list with real sizes**,
  read from the files at build time. On the view level the rows carry a lock and no link.
- **End with "What we need from you":** up to eight plain items curated from `OPEN-ITEMS.md` (in
  `hub.config.json` → `confirm`), and a link to the full list rendered as a page.
- **Say who enables downloads**, with the studio's contact from `hub.config.json` → `contact`. Nothing about
  the studio is hard-coded in the template.

## Build

```bash
cp -r "${CLAUDE_SKILL_DIR}/template/hub/." "<root>/09-hub/"
cp "<root>/09-hub/hub.config.example.json" "<root>/09-hub/hub.config.json"    # then fill it in
cd "<root>/09-hub"
python build.py --dry-run                       # which sections were found; needs no codes
export HUB_VIEW_CODE="<four random words>"      # never echo these
export HUB_DOWNLOAD_CODE="<four other words>"
python build.py                                 # writes _deploy/
node tools/test_gate.mjs _deploy                # ~24 offline checks of the built gate
```

Then serve `_deploy/public/` locally (`python -m http.server -d _deploy/public`), screenshot the sign-in
page and the hub in every language and both themes at 1440 and 390 wide, and look at them. The local server
has no gate; that is fine for layout.

## Deploy (only after the user confirms)

Deploying is outward-facing. Show the user what will be published (`_deploy/hub-manifest.json` lists every
file, its level and size) and get an explicit yes before the first deploy.

```bash
unset NETLIFY_AUTH_TOKEN                         # only if a stale token is set: see traps
netlify sites:create --name <site-name> --disable-linking   # note the site ID it prints
cd "<root>/09-hub/_deploy"
netlify deploy --site <SITE_ID>                  # a draft first: read "Configuration path" and the draft URL
python ../tools/check_live.py <draft-url>        # anonymous checks against the draft
netlify deploy --prod --site <SITE_ID>           # then production, same folder
python ../tools/check_live.py "<production-url>" --with-codes   # the URL the prod deploy printed
```

Attach a custom domain only after `check_live.py` passes on production.

## Netlify traps

- **Always name the site.** A folder can inherit a link from a parent folder's `.netlify/state.json` (a
  home folder that is itself a git repository, say). A deploy without `--site` then lands on that other
  site; in a real run the hub replaced another project's production deploy for half an hour. Read the
  "Deployed to" line of every deploy, and fetch `/` before saying it worked.
- **`--site` picks the target, not the config.** Deploying from a folder nested in another project, the CLI
  used the parent's `netlify.toml`: it ran the parent's build command and applied its redirects. That is why
  `build.py` writes a `netlify.toml` into `_deploy/` and you deploy from there. Check the "Configuration
  path" line of the output.
- **Netlify resolves `base` and `publish` from the git root.** `build.py` finds the nearest git root above
  `_deploy/` and writes `base` relative to it. If the git root it prints is not the project's own (a home
  folder, for instance), create the project's repository first and rebuild.
- **The CLI uploads everything in the publish folder and ignores `.gitignore`.** In a real case, QA
  screenshots and a mailing-list export went live, and a `.env` was one deploy away. Deploy only the
  allow-listed `_deploy/` that `build.py` assembled, never a working folder. Old deploys stay reachable at
  `<deploy-id>--<site>.netlify.app` until deleted.
- **Keep the build step.** The deploy bundles the edge function during its build; `--no-build` was never
  tested with the gate, so do not use it. `command = ""` in the generated config means there is nothing else
  to build.
- **A stale `NETLIFY_AUTH_TOKEN` overrides the login.** Symptom: "Your session has expired" right after a good
  `netlify login`, or "Already logged in via process.env". Unset the variable for every Netlify command.
- **New sites have form detection off.** Irrelevant for the hub (its forms post to the gate), relevant if
  the client's website later uses Netlify Forms.
- **Netlify's own bot check can look like a gate failure.** After many automated requests from one address,
  headless browsers get a Netlify verification page with status 403. A 403 whose body mentions Netlify's
  security check is not the gate. Wait, or test with a visible browser window.
- **Upload size.** A full hub with masters, an alpha MOV and zips can pass 450 MB. The first upload can
  outlast a 10-minute command limit: run it in the background. Netlify uploads only files it does not hold,
  so a repeat deploy is quick.
- **Lazy images are blank in full-page screenshots.** Scroll first, or set `loading="eager"` before capture.

## Repository (optional, after the hub)

A private repository for the project, created in the project root **before** the first deploy. Keep out of
git: `_work/`, frame sequences, AI originals, QA screenshots, the alpha `.mov`, `09-hub/_deploy/`,
`09-hub/.gate-salt`, `09-hub/.env`, `.netlify/` and the client's raw voice note. In `.gitignore`, comments go
on their own lines: `frames/   # note` is read as one pattern and ignores nothing. Check the staged size and
scan for key-shaped strings before the first commit. A 500 MB push in one commit can be dropped on a slow
uplink: commit per deliverable folder and push the commits one at a time.

## Check before sharing

`tools/check_live.py <url> --with-codes` covers these; do them by hand if it cannot run:

1. Anonymous `GET /` → 303 to `/_gate/?next=%2F`; anonymous media → 401; `X-Robots-Tag: noindex`.
2. Wrong code → back to the sign-in page with the error; right code → the hub; `/_gate/logout` signs out.
3. View code: every `/downloads/files/…` URL and every PDF or zip path → 403; `/downloads/` → the
   download-code page; the view code typed there is refused; a film opened as a document → `/`.
4. Download code: `/downloads/` lists every file and each answers 200.
5. In a real browser: the hero loop plays, each film plays with sound, a profile reader opens, a zip
   downloads, `/website/` and each language's home page open and play their own video.
6. Every language and both themes, at 1440 and 390 wide.
