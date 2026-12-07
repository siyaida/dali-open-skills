# Licence gate

**Not legal advice.** This is an engineer's checklist for spotting risk early. Before selling
anything built on someone else's code, have a lawyer read the actual licence files.

## How to run the gate

1. `python ${CLAUDE_SKILL_DIR}/scripts/licence_scan.py <repo>` - lists every licence file, guesses
   its family, flags riders, open-core folders, package licence fields and install hooks.
2. `gh api repos/OWNER/REPO --jq .license.spdx_id` - GitHub's own detector. `NOASSERTION` on a
   file that starts with a standard licence header almost always means extra text was added.
3. Read every listed file in full. Read `TRADEMARK*` files and any "Licensing" page on the
   project's website.
4. Place the project in the table below, write the result into `HANDOFF.md`, and get the
   user's explicit decision for anything RED.

## Decision table (verified 2026-12; not legal advice)

| Family | Examples (SPDX) | Sell a self-hosted product on it? | What you must do | Traps |
|---|---|---|---|---|
| Permissive | MIT, BSD-2-Clause, BSD-3-Clause, ISC, Apache-2.0 | Yes | Keep copyright lines and licence text. Apache-2.0: keep the NOTICE content, mark files you changed | Apache-2.0 grants no trademark rights (section 6). BSD-3-Clause forbids using upstream names to endorse your product |
| Public domain | Unlicense, CC0-1.0 | Yes | Nothing required; credit anyway | CC0 does not license patents or trademarks |
| Weak copyleft | MPL-2.0, LGPL-2.1, LGPL-3.0, EPL-2.0 | Yes | Changes to covered files stay under that licence and their source goes to recipients. LGPL: let users relink the library | Keep per-file licence headers |
| Strong copyleft | GPL-2.0, GPL-3.0 | Yes - you may charge for copies and support - but buyers get GPL rights | Give recipients the complete corresponding source under the GPL (or a written offer). Add no further restrictions | You cannot stop a buyer from redistributing. Check "only" vs "or later" when mixing code |
| Network copyleft | AGPL-3.0 | Yes, as GPL, plus section 13 | Users who interact with your modified version over a network must be offered its corresponding source | A rebrand is a modification. A private vendor repo does not satisfy section 13 for the client's users: add a "Source" link in the running app |
| Standard licence + rider | "AGPL-3.0 with additional terms", Commons Clause riders, user-count caps, "no commercial monetization" | **Not without written permission** | Read every added clause. Ask the copyright holder | GitHub shows `NOASSERTION`. GPL-3.0 and AGPL-3.0 section 7 let recipients remove "further restrictions", but relying on that against the copyright holder's own terms is contested: do not build a business on it without counsel |
| Source-available | BUSL-1.1, SSPL-1.0, Elastic-2.0, FSL (Functional Source License), Sustainable Use License, PolyForm | Usually no for resale or for hosting it for others | BUSL: read the Additional Use Grant and Change Date. FSL: no "Competing Use" until it converts (two years per release). SSPL: offering it as a service pulls your whole service stack under SSPL | Not open source under the OSI definition. Terms differ per project, so read them |
| Open-core folder | `ee/`, `enterprise/`, `premium/` under a commercial licence | Core: per its own licence. Folder: no production use without the upstream's subscription | Prove the folder never runs in production (feature flags, no payment keys, build exclusion), or license it | The folder is usually imported by the build, so it stays in the tree; "not invoked" must be demonstrated, not assumed |
| No licence | - | No | Ask the author to add a licence or grant permission in writing | Public on GitHub is not permission. GitHub's terms let others view and fork on GitHub, nothing more |

## Reading a rider

Riders are usually inserted **above** the standard licence body or appended after
"END OF TERMS AND CONDITIONS". Look for:

- "commercial purposes", "monetizing", "selling access", "paid service"
- "enterprise license", "organisations with N or more employees / users"
- "without written permission", "non-compete", "competing product"
- exemptions ("personal, educational, research use") - these define the only safe zone

Write the rider's effect in one sentence in `HANDOFF.md`, quoting the clause.

## The open-core trap

`LICENSE` at the root says one thing; a second licence file deeper in the tree says another.
Typical shape: `apps/web/ee/LICENSE.md` under a commercial licence that allows development and
testing but forbids production use without a subscription. The folder holds billing or
enterprise features and is imported by the build.

What to do:

1. List every licence file (the scan does this) and map each to the folders it covers.
2. Find how the app reaches that code: feature flags, payment-provider keys, licence checks.
3. Configure deployments so it never runs (for example: premium checks bypassed by the
   project's own self-host flag, and no payment-provider keys set), then verify by reading the
   code path and the logs, not by assuming.
4. Document the mechanism in `<folder>/VENDOR-NOTE.md`, `NOTICE` and `docs/LICENSING.md`.

## Copyleft obligations, concretely

- **GPL / AGPL charge model.** You may charge for copies, setup, hosting and support. You may not
  add restrictions on what recipients do with the code. "We sell services, not licences" is a
  sales framing, not a legal requirement.
- **AGPL section 13.** If the client runs your modified version for users over a network, those
  users must be offered the corresponding source. Put a "Source" link in the app footer to an
  archive the deployment owner controls (a tarball of the exact commit, or a repo they host).
- **Corresponding source** includes your branding and UI changes, build scripts and the
  Dockerfile you use.

## Trademarks

Open-source licences license copyright (and sometimes patents), not trademarks. Remove the
upstream's name and logo from the product identity. A factual line such as "built on the
open-source X" is usually fine unless the project's trademark policy says otherwise; never imply
endorsement or an official edition.

## What to ask the upstream when you need permission

Send a short written request that covers: what you will sell (self-hosted product, hosted
service, white-label), to whom and how many users, which features (including open-core ones),
attribution you will show, term, territory and price. Get the answer in writing, signed by
someone who can bind the copyright holder. Keep it with `NOTICE`.

## Templates

`${CLAUDE_SKILL_DIR}/templates/NOTICE.md`, `LICENSING.md`, `EE-NOTE.md` - fill every `{{...}}`.
