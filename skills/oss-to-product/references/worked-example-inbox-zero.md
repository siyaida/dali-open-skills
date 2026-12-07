# Worked example: Inbox Zero to "Lumora Mail Pilot"

**Lumora** is a fictional vendor (see the brand file in `examples/`). **Inbox Zero** is a real,
public open-source AI email assistant (`github.com/elie222/inbox-zero`). The facts below were
checked against the upstream repository on **2026-12-07**; re-check them, because licences and
build files change. Commands to re-verify are given for each.

The goal: an executive-mailbox autopilot for Microsoft 365 and Gmail, self-hosted in the client's
cloud, sold by Lumora as "Lumora Mail Pilot".

## Phase 1 - the licence gate says RED (and that is the main lesson)

```bash
python ${CLAUDE_SKILL_DIR}/scripts/licence_scan.py inbox-zero
gh api repos/elie222/inbox-zero --jq .license.spdx_id        # -> NOASSERTION
gh api "repos/elie222/inbox-zero/commits?path=LICENSE" --jq '.[].commit.author.date'
```

What the scan and a full read show:

1. **Root `LICENSE` = AGPL-3.0 text plus "Additional terms for Inbox Zero"**, added in May 2025.
   The rider forbids, without written permission from the upstream company, commercial use that
   monetizes the software itself ("selling access to the software, offering it as a paid
   service, or incorporating it into a commercial product"), and requires an **enterprise
   licence for organisations with five or more business users**. Personal, educational,
   research use and organisations under five business users are exempt.
2. **`apps/web/ee/LICENSE.md` = a separate commercial licence** ("may only be used in
   production" with a commercial subscription; development and testing allowed). It covers
   `apps/web/ee/billing/` (Stripe, Lemon Squeezy, Apple billing). The folder is imported by the
   build, so it stays in the tree.
3. **Root `package.json` has `"postinstall": "sh clone-marketing.sh"`**, a hook that fetches the
   upstream's marketing site. It does not belong in a vendor distribution.

Verdict for "Lumora sells Mail Pilot to a 40-person client": **not allowed without a written
agreement with the upstream company.** GitHub's detector returning `NOASSERTION` is the cheap
early signal. An earlier version of this workflow treated the project as "AGPL plus an `ee/`
folder" and planned to sell setup and support; the rider changed the answer. Re-run the gate on
every engagement.

Options to put to the user:

| Option | What happens next |
|---|---|
| A. Ask the upstream for a reseller or enterprise agreement | Send the request in `licence-gate.md`; continue the phases below once it is signed |
| B. Choose another engine | Re-run Phase 0 and Phase 1 on the candidate |
| C. Internal evaluation only | Continue Phases 2 to 4 to learn the system; do not sell, deploy for a client or publish a site |

The rest of this example assumes option A was signed, because the technical lessons are the
same either way.

## Phase 2 - make it run

Facts (re-verify with `gh api repos/elie222/inbox-zero/contents/<path> --jq .content | base64 -d`):

- `docker-compose.yml` pulls `ghcr.io/elie222/inbox-zero:latest` and has profiles: `all`
  (Postgres and Redis included), `local-redis`, `local-db`, `queue-worker`.
- The self-hosting docs (`docs/hosting/self-hosting.mdx`) run
  `docker compose --env-file apps/web/.env --profile all up -d` and warn that compose-time
  `${...}` values are resolved before service `env_file` entries: link `apps/web/.env` to a root
  `.env`, or pass `--env-file`.
- The app's env contract is `apps/web/.env.example` and `apps/web/env.ts` (zod-validated).
  `python ${CLAUDE_SKILL_DIR}/scripts/gen_env.py apps/web/.env.example --out apps/web/.env`
  generated nine self-issued secrets (auth, encryption secret and salt, cron, internal API key,
  verification tokens) and listed the provider keys to fill (LLM, Google or Microsoft OAuth).
- Emulators: the web app depends on `@inbox-zero/emulate` (`--service google` / `microsoft`).
  Its CLI has `--host` (default `127.0.0.1`; use `0.0.0.0` for container access) and
  `--base-url` (override the advertised URL). The repo also ships
  `apps/web/scripts/emulator/stack.mjs` (`pnpm -F inbox-zero-ai emulator:up`), which runs the real
  backend with the Google and Microsoft emulators on loopback and avoids the Docker networking
  trap entirely.

On the original run (prebuilt image in Docker, emulator on the host) every trap in
`gotchas.md` section 1 appeared in order: boot failure on an empty topic name, container unable
to reach the host, discovery advertising `localhost`, then the browser unable to resolve
`host.docker.internal`. With all fixes the token exchange completed (visible in the web
container log); the emulator's Graph `/v1.0/me` then refused the account link, which is an
emulator limit and was reported as such.

## Phase 3 - legal to resell (with the agreement in hand)

- `NOTICE`: Inbox Zero, URL, AGPL-3.0 with additional terms, the upstream SHA, the signed
  agreement reference, and the `ee/` exception.
- `apps/web/ee/VENDOR-NOTE.md`: deployments set `NEXT_PUBLIC_BYPASS_PREMIUM_CHECKS=true` and no
  payment-provider keys, so no `ee/billing` path runs. Verify on the current code by tracing the
  flag, and confirm in logs that no billing calls happen.
- Remove the `postinstall` marketing clone.
- AGPL section 13: the running app gets a "Source" link to an archive of the exact commit.

## Phase 4 - the running app becomes Lumora Mail Pilot

- `apps/web/env.ts` defines `NEXT_PUBLIC_BRAND_NAME` (default `"Inbox Zero"`),
  `NEXT_PUBLIC_BRAND_LOGO_URL`, `NEXT_PUBLIC_BRAND_ICON_URL`, `NEXT_PUBLIC_SUPPORT_EMAIL` and
  `NEXT_PUBLIC_SELF_HOSTED_LOGIN_FOOTER_TEXT`.
- `docker/Dockerfile.prod` builds with a fixed list of `NEXT_PUBLIC_*_PLACEHOLDER` values that
  `docker/scripts/replace-next-public-placeholders.sh` swaps at start. The list includes the
  login footer text and the premium-checks flag; it does **not** include the brand name. So on the
  prebuilt image the footer can say "Lumora Mail Pilot" while the header still says
  "Inbox Zero".
- Fix: change the build-time defaults (brand name, logo, icon, support email) and build with
  `docker/Dockerfile.local`; point compose at the local image.
- Claims: `apps/web/locales/*/landing.po` carries strings such as "SOC 2 Type 2 certified" and
  "SOC2 Compliant". True for the upstream's hosted service, false for a Lumora self-host.
  `brand_scan.py inbox-zero --name "Inbox Zero" --name getinboxzero --claims --assets` finds them;
  remove or rewrite them, and do not ship the upstream landing pages at all if the product is
  app-only.

## Phase 5 - sales apparatus

Install README with a Microsoft Entra ID app registration guide written for the client's tenant
(redirect URI, Graph permissions, admin consent), adapted from upstream
`docs/hosting/microsoft-oauth.mdx`; docs pack; a bilingual
English and Arabic site and deck in Lumora's colours (`#F6F4EF` paper, `#11141B` ink,
`#5B8CFF` signal blue, `#F2B84B` ember), Inter and IBM Plex Sans Arabic; a private repo under the
vendor's GitHub owner (after a yes); `HANDOFF.md`.

Honest copy example: "Lumora Mail Pilot is built on the open-source Inbox Zero engine, licensed to
Lumora under a commercial agreement. It runs in your cloud. Drafts only by policy; sending stays
locked until your team switches it on."
