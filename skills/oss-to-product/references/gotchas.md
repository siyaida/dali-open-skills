# Hard-won gotchas

Each of these cost hours on a real productization run. Front-load them.

## 1. OAuth emulator: "reaches consent" is not "completes the token exchange"

Mature apps often ship a local OAuth or API emulator (Google, Microsoft Entra ID, Stripe...) so
you can demo without a real tenant. Getting the browser to the consent screen is easy. Getting
the **server-side token exchange** to complete when the app runs in Docker and the emulator runs
on the host is the trap. Causes, in the order you hit them:

1. **Boot fails on a missing env var.** The app validates env at startup; one empty value (a
   pub/sub topic name, a client id) aborts with an opaque stack trace. Fill every validated key,
   even for the demo.
2. **The emulator listens on loopback only.** Many emulators bind `127.0.0.1` by default, so a
   container cannot reach them at all. Start them on `0.0.0.0` (often a `--host` flag).
3. **The container cannot resolve the host.** Add to the web **and** worker services:
   ```yaml
   extra_hosts:
     - "host.docker.internal:host-gateway"
   ```
   (Docker Desktop resolves it already; Linux Docker Engine needs this line.)
4. **The emulator advertises `localhost` in its OIDC discovery document.** The OAuth library
   reads `token_endpoint` from discovery; inside the container `localhost` is the container
   itself, so the exchange fails with `fetch failed`. Start the emulator with a base-URL override
   (often `--base-url http://host.docker.internal:PORT` or an env var) so discovery advertises a
   host the container can reach.
5. **Now the browser cannot resolve that host.** For a human operator: one hosts-file line,
   `127.0.0.1 host.docker.internal` (needs admin). For automated QA without admin rights,
   launch Chromium with `--host-resolver-rules="MAP host.docker.internal 127.0.0.1"`.
6. **Emulator fidelity is the last wall.** After the exchange, the app fetches the profile
   (for Microsoft Graph, `/v1.0/me`). Some emulators lack a mailbox or reject their own token
   there. That is an emulator limit, not a product defect. Say so; do not fake the dashboard.

Simplest path when it exists: an upstream-provided "emulator stack" script that runs the app
and the emulators together on loopback sidesteps steps 2 to 5. Check for one before wiring
Docker networking by hand.

## 2. Prebuilt image vs build from source: why most rebrands are inert

- Framework bundlers inline public env values at **build time** (Next.js `NEXT_PUBLIC_*`, Vite
  `VITE_*`). Prebuilt images work around this by building with placeholder strings and running
  an entrypoint that swaps a **fixed list** of placeholders at container start. Read the
  Dockerfile (`ARG ..._PLACEHOLDER` lines) and the entrypoint script, or watch the boot log,
  to learn which values are in that list.
- Values in the list (login footer text, feature flags) change with env vars. Values outside
  it - usually the **brand name**, logo and page titles - are baked in. Setting the env var on the
  prebuilt image does nothing, and editing the source default does nothing either, **unless you
  build from source**.
- So: set the runtime vars the image supports, change the build-time defaults in source, build
  the local image (the project's local Dockerfile), and point compose at it. Verify with a
  screenshot of the running login page and its tab title.

## 3. Compose interpolation reads a different file than the app

`${VAR}` in `docker-compose.yml` is resolved by Compose before any service `env_file` is read.
If the app's env lives at `apps/web/.env`, a sidecar that gets `${REDIS_TOKEN}` from compose sees
an empty value. Link or copy the app env to the repo root as `.env`, or run
`docker compose --env-file apps/web/.env ...`. Symptom: the app and its sidecar disagree on a
token and every request returns 401.

## 4. Secrets and env

- Generate self-issued secrets fresh (`scripts/gen_env.py`). Never put a random value in a
  third-party key: the app will think the integration is configured and fail later, far from
  the cause.
- `.env*` is gitignored before the first `git add`. So are deploy-token files and site-id files.

## 5. Git history hygiene

- The vendor distribution starts with **fresh history**: copy the tree without `.git`, then
  `git init -b main`, set `user.name` / `user.email` from the brand file **in this repo only**
  (`git config user.name ...`, not `--global`), and put the upstream URL and SHA in the first
  commit message and in `NOTICE`.
- On Windows PowerShell, piping `git add -A` into `Select-Object -First N` can stop the
  pipeline and kill `git add` mid-run. Stage first, count separately
  (`git diff --cached --name-only | Measure-Object`).
- If other agents or tools write into the same folder, stage explicit paths, not `-A`.

## 6. Static-site deploys upload everything

Some host CLIs (the Netlify CLI with `--dir .` is one) upload every file in the publish folder
and ignore `.gitignore`. A `.env`, QA screenshots or scratch JSON can go live, and old deploys
keep serving them at their unique deploy URLs. Deploy from a staged copy of `git ls-files`
(or a dedicated `dist/`), never from a working folder. If something leaked: redeploy clean, delete
the old deploys, and check the old deploy URL returns 404.

Also: a stale host token in an environment variable (for example `NETLIFY_AUTH_TOKEN`) silently
overrides a fresh CLI login and reports "session expired". Unset it for the command.

## 7. Verify empirically, always

Screenshot the running login page (branding), the consent screen (integration), the first
screen after sign-in, and grep the container logs for the exchange or job line. A claim without
evidence is not a cleared bar.
