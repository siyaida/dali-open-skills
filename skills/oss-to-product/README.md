# OSS to Product

> A mature open-source repo and your brand file go in; a self-hosted product you can legally sell, with proof it runs, comes out.

A rebrand plus a README is not a product. This skill makes Claude clear four bars before it calls
the work done: it runs end to end with evidence, it is legal to resell, it is your product inside
the running app, and it ships with everything a salesperson needs. The value is in the traps it
already knows: licence riders and open-core folders, OAuth emulators that stop one step short,
and rebrands that never reach the running app.

## What you get

| Output | What it is |
|---|---|
| Licence verdict | GREEN / YELLOW / RED scan of every licence file, rider and `ee/` folder, plus a decision table (not legal advice) |
| Running stack + evidence | Demo env with fresh secrets, fail-loud readiness check, screenshots and log lines of a real flow |
| Legal files | `NOTICE`, `docs/LICENSING.md`, a vendor note on the commercial-licence folder, copyleft source offer |
| Rebranded runtime | Your name, logo, titles, footer and emails in the running app; borrowed compliance claims removed |
| Sales pack | Install README, docs pack, site and deck in your languages, private repo, `HANDOFF.md` |

## Example

You say: *"Productize Inbox Zero as Lumora Mail Pilot. Brand file attached."*

Claude scans the licences first and stops: since May 2025 Inbox Zero's AGPL licence carries
added terms that restrict commercial monetization and require an enterprise licence for
organisations of five or more users, and `apps/web/ee/` sits under a separate commercial
licence. It sets out three options: ask the upstream for an agreement, pick another engine, or
evaluate internally only. Once you choose, it runs the stack with the bundled emulators, builds
the image from source so the header reads "Lumora Mail Pilot", strips the "SOC 2 certified"
strings, and writes the sales pack. The full run is in
`references/worked-example-inbox-zero.md`.

## Requirements

- git, Python 3.10+, Docker with Compose v2, plus the target project's toolchain (often Node 22+
  and pnpm).
- Optional: GitHub CLI (`gh`) for the private repo, Playwright for screenshots and PDF export, a
  static-host CLI for the site.
- No paid APIs of its own. The target app may need an LLM key for real use; the demo can run on
  emulators. Time: half a day to two days, depending on the project.

## Install

```
/plugin install product-engineering@dali-open-skills
```

Manual: copy `skills/oss-to-product` to `~/.claude/skills/`.

## How it works

```
0 Intake       brief pack, fork-vs-build, upstream SHA, 3 parallel read-only analyses
1 Licence gate licence_scan.py + full read + decision table  -> stop on RED, user decides
2 Run          gen_env.py, compose up, wait_ready.py, emulator wiring, evidence
3 Legal        NOTICE, LICENSING.md, VENDOR-NOTE, source offer, drop upstream hooks
4 Rebrand      runtime vs build-time values, build from source, brand_scan.py until clean
5 Sell         README, docs pack, site + deck (parallel, with critics), private repo, handoff
6 Review       product-critic attacks the four bars; every fix re-verified
```

Confirmation gates before: continuing past a RED licence, creating a remote repo, deploying,
sending anything to a client.

## Gotchas it already knows

- A modified licence shows as `NOASSERTION` in GitHub's API: read the whole file, riders hide above the preamble.
- `ee/` folders under a commercial licence are imported by the build; "not invoked" has to be shown, not assumed.
- AGPL section 13 needs a source offer in the running app; a private repo does not cover the client's users.
- Prebuilt images swap only a fixed list of placeholders at start; the brand name is usually baked in at build time.
- Emulators bind loopback and advertise `localhost` in OIDC discovery; containers then fail the token exchange.
- Compose resolves `${VAR}` before `env_file`; a sidecar silently gets an empty token.
- Never fake third-party keys in a demo `.env`; the app will think the integration is configured.
- Static-host CLIs can upload `.env` and screenshots from a working folder; deploy from `git ls-files`.

## Limits

- Not legal advice. The scan finds files and phrases; a person, ideally a lawyer, reads them.
- It does not negotiate licences or sign agreements.
- It cannot make an emulator do what only a real tenant can; it reports where the demo stops.
- Site and deck quality depend on your brand file and copy; it will not invent clients, numbers
  or certifications.

## Origin

Distilled from a real productization of an open-source email assistant into a vendor-branded,
self-hosted product. Examples use the fictional brand Lumora; Inbox Zero is named because it is
public and the subject of the worked example.
