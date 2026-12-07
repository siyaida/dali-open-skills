---
name: oss-to-product
description: >-
  Turns a mature open-source repository into a sellable, self-hosted product under any vendor
  brand, and does not call it done until four bars are cleared - it runs end to end with
  evidence, it is legal to resell (licence audit including open-core ee/ folders and licence
  riders), it is the vendor's product at runtime (app chrome rebranded, borrowed compliance
  claims removed), and it is sellable (install README, docs pack, site, deck, private repo,
  handoff). Use when the user says "productize this OSS project", "turn this open-source repo
  into our product", "fork and sell this repo under our brand", "white-label and productize a
  GitHub project", "make this open-source app a real product we can sell", or hands over a brief
  plus a target repo. The vendor brand is an input file, never hard-coded.
license: MIT
compatibility: >-
  Needs git, Python 3.10+, Docker with Compose v2, and the target project's toolchain (often
  Node 22+ and pnpm). Optional: GitHub CLI (gh) for the private repo, Playwright for evidence
  screenshots and PDF export, a static-host CLI for the site. Windows, macOS or Linux.
metadata:
  version: "2.0.0"
  last-verified: "2026-12-07"
---

# OSS to Product

Turn a mature open-source project into a product a vendor can sell and a client can run in
their own infrastructure. A rebrand plus a README is not a product. A product clears four bars:

| Bar | Done means | Evidence |
|---|---|---|
| 1. It runs | The stack comes up, the main integration connects, one real flow completes | Screenshots + the log line of the token exchange or job |
| 2. Legal to resell | Every licence read, riders and open-core folders found, obligations met | `NOTICE`, `docs/LICENSING.md`, licence scan output, user sign-off |
| 3. Vendor product at runtime | The *running* app shows the vendor's name, title, footer, emails; no borrowed claims | Screenshot of the running login page and tab title; brand scan clean |
| 4. Sellable | Install README, docs pack, site, deck, private repo, handoff | The files, the deployed URL (if approved), the repo URL |

Miss one and it is not done. Never mark a bar cleared on assumption.

## Inputs

1. **Target repo** URL (and optionally a brief pack: research, architecture, runbook files).
   Where the prompt and the brief files disagree, the files win; say so.
2. **Brand file** describing the vendor and the product. Copy
   `${CLAUDE_SKILL_DIR}/examples/lumora.brand.json` and fill it. If the user has none, ask for:
   vendor name, product name, domain, support email, colours, fonts, languages, git identity,
   GitHub owner. Never invent vendor facts (clients, certifications, numbers).
3. **Client name** (optional) for "Prepared for ..." on the deck.
4. **Deploy target** for the site (optional) and the GitHub owner for the private repo.

Work in a fresh folder outside the vendor's other projects, for example `./<product-slug>/`.

## Phase 0 - Intake and fork-vs-build

1. Read the brief pack end to end. Default to **Track A: self-host the OSS engine** for
   time-to-value. A custom rebuild (Track B) is a roadmap option, written as "roadmap only, not
   built, scoped separately" - all three qualifiers.
2. Shallow-clone the repo and record the exact upstream commit SHA (`git rev-parse HEAD`). It goes
   in `NOTICE` and the first commit message.
3. Fan out three read-only analyses in parallel with the **Agent** tool (one message, three
   calls; `subagent_type: "Explore"` if available, else general-purpose):
   - **Licence**: every licence file, open-core folders, package licence fields, install hooks.
   - **Run path**: self-host docs, compose files and profiles, Dockerfiles, the env contract
     (`env.ts`, `.env.example`), how the main integration authenticates, any bundled emulators.
   - **Brand surface**: where the product name, logo, titles, footer, support email and trust
     claims live; which values are runtime env vars and which are baked at build time.
   Ask each for file paths and line numbers, not prose.

## Phase 1 - Licence gate (before any build effort)

1. Run the scanner and read its output:
   `python ${CLAUDE_SKILL_DIR}/scripts/licence_scan.py <repo>`
2. Cross-check GitHub's detector: `gh api repos/OWNER/REPO --jq .license.spdx_id`.
   `NOASSERTION` on a repo whose LICENSE starts with a standard header means the text was
   modified - usually a rider. Read the whole file.
3. A human (you, then the user) reads **every** licence file the scan lists. The scan is a
   heuristic; it finds files, it does not interpret them.
4. Classify with the decision table in `references/licence-gate.md` (not legal advice).
5. **Gate.** If the verdict is RED (no licence, source-available, a rider restricting commercial
   use, or an open-core folder that cannot be proven inert), stop and present the options:
   get written permission or a commercial licence from the upstream; pick another engine; or
   continue as an internal evaluation only, within whatever exemptions the licence grants.
   Continue only on the user's explicit choice, and recommend a lawyer before any sale.

## Phase 2 - Make it actually run

1. Create the demo env without leaking secrets:
   `python ${CLAUDE_SKILL_DIR}/scripts/gen_env.py <path>/.env.example --out <path>/.env`
   It generates only self-issued secrets and lists provider keys and empty keys for you to fill.
   Fill every key the app validates at boot - one missing value aborts startup opaquely.
2. If compose interpolates `${VAR}` at compose time, the root `.env` must carry the same values
   as the app's env file (link it, or pass `--env-file`). See `references/gotchas.md`.
3. Bring the stack up with the project's own command, then wait fail-loud:
   `python ${CLAUDE_SKILL_DIR}/scripts/wait_ready.py http://localhost:3000/login --logs-hint "docker compose logs --tail 200 web"`
4. Connect the main integration without real cloud credentials if the project ships an OAuth or
   API **emulator**. Disclose it as an emulator demo in every sales asset. Read the emulator
   networking traps in `references/gotchas.md` first - they decide whether you reach the consent
   screen or actually complete the token exchange.
5. Capture evidence with Playwright or the browser: login page, consent screen, the first
   screen after sign-in, and the container log line proving the exchange. Save under
   `evidence/` with a one-line caption each. If the emulator cannot complete the last step,
   say exactly where it stops and why; never fake a dashboard.

## Phase 3 - Make it legal to resell

Write these from `${CLAUDE_SKILL_DIR}/templates/`:

- `NOTICE` - upstream name, URL, licence, copyright lines, upstream SHA, open-core exceptions.
- `docs/LICENSING.md` - plain language for the buyer: what they receive, what they may do,
  what the vendor charges for, the open-core caveat, and the source-offer mechanism.
- `<open-core-dir>/VENDOR-NOTE.md` (from `EE-NOTE.md`) - the exact mechanism that keeps the
  commercial-licence code from running in production (flags, missing keys, build exclusion),
  and how you verified it.

Also:
- **Copyleft source offer.** For AGPL engines, users who interact with the deployed app over a
  network must be offered the corresponding source of the version running. A private vendor
  repo does not satisfy that for the client's users; add a "Source" link in the app footer to a
  source archive the deployment owner controls. GPL: ship source (or a written offer) with any
  binaries or images you hand over.
- Remove fragile upstream hooks that do not belong in a distribution (for example a
  `postinstall` that clones the upstream's private marketing repo).
- Keep upstream attribution visible: README, `NOTICE`, site footer, deck.

## Phase 4 - Make the running app the vendor's product

Know the mechanism before editing; most rebrand attempts are inert.

1. Inventory first: `python ${CLAUDE_SKILL_DIR}/scripts/brand_scan.py <repo> --name "<Upstream Name>" --claims --assets`
2. Separate **runtime** values (env vars the container swaps at start) from **build-time** values
   (inlined into the bundle). Read the Dockerfile and entrypoint: prebuilt images often replace
   only a fixed list of placeholders. A brand name outside that list cannot change at runtime.
3. Do both: set the runtime env vars the image supports (footer text, support email, sender
   address), and change the build-time defaults in source, then **build from source** and point
   compose at the local image.
4. Delete borrowed claims from every surface: SOC 2, ISO 27001, CASA tiers, HIPAA, awards,
   testimonials, user counts. They are true for the upstream's hosted service, false for the
   vendor's self-hosted build. Keep the "built on the open-source X" provenance.
5. Re-run `brand_scan.py ... --fail-on-hit` until user-facing and claim hits are zero (allowed:
   attribution files, code imports). Screenshot the running login page and tab title.

## Phase 5 - Ship the sales apparatus

Full list and the build workflow: `references/deliverables-checklist.md`. In short:

- **Install README**: 15-minute quickstart, production integration guide (the OAuth app
  registration upstream docs usually skip), build-from-source, licensing pointer.
- **Docs pack** in `docs/pack/`: research, architecture, infra, plain-language rules, runbook.
- **Site** and **deck** from one shared `marketing/COPY.md` in every language of the brand file,
  colours and fonts from the brand file, honest copy. Build site and deck in parallel with the
  Agent tool, each followed by an adversarial critic and a fix pass. A PPTX, if asked for, must
  be native editable shapes and text, never one screenshot per slide.
- **Private repo**: fresh history, upstream SHA in the first commit, the vendor's git identity
  from the brand file.
- **Handoff** (`HANDOFF.md` from the template): demo script, proven vs needs-real-credentials,
  licence position, honesty guardrails.

## Phase 6 - Adversarial review

Attack the work along the four bars. If the `product-critic` subagent is installed, use it;
otherwise spawn a general-purpose Agent with the prompt in
`${CLAUDE_SKILL_DIR}/agents/product-critic.md`. Typical finds: upstream brand still visible at
runtime, an unflagged open-core folder or rider, a demo that reaches consent but never
completes, overclaiming copy. Fix, then re-verify with screenshots and logs.

## Confirmation gates

Ask the user and wait for a clear yes before each of these:

1. Continuing past a RED licence verdict (record the choice in `HANDOFF.md`).
2. Creating any remote repository (`gh repo create ... --private`) or pushing to it.
3. Deploying the site anywhere public.
4. Sending anything to a client or prospect.

## Honesty guardrails (never regress)

- Attribute the engine plainly: "built on the open-source X (licence)". Never imply the vendor
  wrote the core.
- Self-hosted means client-owned data; name exactly which external APIs receive what.
- Policy is not physics: "drafts only by policy, with a no-send lockdown in the rollout
  checklist", not "structurally impossible to send".
- Prices are indicative, in the client's currency, subject to scoping.
- Emulator demos are labelled as emulator demos.
- No invented statistics, logos, testimonials or compliance badges.

## Scripts

| Script | Job |
|---|---|
| `scripts/licence_scan.py PATH [--json] [--fail-on red]` | Licence files, families, riders, open-core folders, install hooks; GREEN/YELLOW/RED |
| `scripts/brand_scan.py PATH --name X [--claims --assets --fail-on-hit]` | Upstream brand residue and borrowed claims, before and after |
| `scripts/gen_env.py EXAMPLE --out .env [--dry-run]` | Demo env with fresh self-issued secrets; lists what you must fill |
| `scripts/wait_ready.py URL [--timeout 300]` | Fail-loud readiness poll |

All are Python 3.10+ standard library; each has `--help`.

## References

- `references/licence-gate.md` - read in Phase 1: decision table (not legal advice), riders,
  the open-core trap, copyleft source offers, what to ask the upstream.
- `references/gotchas.md` - read before Phase 2 and Phase 4: emulator networking, prebuilt
  image vs source build, compose env interpolation, git and deploy hygiene.
- `references/deliverables-checklist.md` - read in Phase 5: the "is it a product" checklist and
  the parallel site and deck workflow.
- `references/worked-example-inbox-zero.md` - read for a concrete run: Inbox Zero to a
  fictional "Lumora Mail Pilot", with the licence facts as verified in December 2026.
