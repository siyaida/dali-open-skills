---
name: twenty-apollo-bridge
description: >-
  Bridges Apollo.io prospecting and enrichment into Twenty CRM, MCP-first. Searches and enriches
  people and companies in Apollo, seeds them into Twenty as people linked to their employer
  companies, and enriches existing Twenty contacts. A configurable default market is enforced before
  any credit is spent, every write is deduped against the CRM, and the user sees a credit estimate
  and a dry-run preview before anything is written. Falls back to a standard-library Python REST
  script when the MCP servers are not connected. Use when the user says "seed leads from Apollo into
  Twenty", "enrich this Twenty contact with Apollo", "prospect an ICP list into the CRM", "find
  heads of operations at logistics firms in our market", "sync Apollo to Twenty" or "add this
  company and its people to the CRM".
license: MIT
compatibility: >-
  Needs a Twenty CRM workspace (cloud or self-hosted) and an Apollo.io account with credits.
  Preferred: the Apollo MCP server (OAuth) and the Twenty MCP server (OAuth or API key) connected in
  the client. Fallback: Python 3.10+ with APOLLO_API_KEY and TWENTY_API_KEY in the environment or a
  gitignored .env file. No other dependencies.
metadata:
  version: "2.0.0"
  last-verified: "2026-12-07"
---

# Apollo to Twenty CRM bridge (MCP-first)

Apollo finds and enriches people and companies. Twenty is the system of record. This skill moves
data one way, Apollo into Twenty, with four disciplines: **market first, search before enrich,
dedupe before write, preview before write.**

## Configure once

1. Copy `${CLAUDE_SKILL_DIR}/bridge.config.example.json` to `bridge.config.json` in the user's
   working folder (never commit it). Fill in the Twenty URL, the **default market**, the credit cap
   per run, and any workspace IDs (owners for round-robin, custom field names). No keys go in it.
2. Connect the MCP servers (preferred):
   ```bash
   claude mcp add --transport http apollo https://mcp.apollo.io/mcp      # then /mcp -> authenticate (OAuth)
   claude mcp add --transport http twenty https://crm.lumora.example/mcp  # OAuth; or add
   #   --header "Authorization: Bearer <key>"  (stores the key in your Claude config; OAuth avoids that)
   ```
   Twenty generates the exact snippet under **Settings → AI → MCP**. Restart the client after
   changing MCP config.
3. Fallback only: put `APOLLO_API_KEY` and `TWENTY_API_KEY` in the environment or a gitignored `.env`,
   then `python "${CLAUDE_SKILL_DIR}/scripts/bridge.py" check-config`.

## The default market (hard rule)

Every prospect and seed run targets `market.countries` (and `market.cities` if set) from the config.

| Rule | Detail |
|---|---|
| Filter at search | Apollo `organization_locations` (company HQ) and/or `person_locations` per `market.matchOn`. |
| Filter before enrich | Never spend credits on rows already known to be out of market. |
| Drop before seed | After enrichment, drop people whose person and company countries are both outside the market (`matchOn: either`), or per the configured mode. |
| Unknown country | Hold for review; do not seed. |
| Expanding | Only when the user explicitly says so for this run ("include France", "go EU-wide"). Say in the summary that the run was expanded. |

Add to every run checklist: `[ ] market filters on the Apollo search` and
`[ ] out-of-market rows dropped before enrich and before seed`.

## Decision order

1. **Apollo MCP** for search, enrichment, sequences, analytics. Tool names differ by client
   (`mcp__apollo__...`, `apollo__...`): discover them, map by capability, never invent a name.
2. **Twenty MCP** for people, companies, opportunities, notes, tasks, workspace members. Discover
   the surface first (`get_workspace_schema` or `list_object_metadata_names`; in meta mode,
   `learn_tools` before `execute_tool`). Details: [references/twenty.md](references/twenty.md).
3. **REST fallback** (`scripts/bridge.py`) only if a required MCP server is missing in the session.

Never write prospects into **Apollo's own contacts** when the user asked for Twenty, unless they
want both.

## Credits and safety (non-negotiable)

| Rule | Detail (Apollo docs, verified 2026-12-07) |
|---|---|
| Ask for a cap first | Agree a credit cap per run (config `apollo.maxCreditsPerRun`). |
| Search is free | People search costs 0 credits and returns no emails or phones. |
| Warn before burn | People enrichment: 1 credit per person when data is found (+8 if a mobile number is returned). Company enrichment: 1 per company. Company search: 1 per page. |
| Estimate | `bridge.py estimate --people N` (or do the arithmetic) and show it before enriching. |
| No phones by default | Mobile reveal costs 8 extra credits each and needs a webhook or `poll_only`. Only on request. |
| Sequences can send | Enrolling contacts in a live Apollo sequence can start outbound email. Confirm sequence and mailbox first. |
| One-off email | Show To/Cc/Bcc and body; send only on an explicit yes. |
| Training off | Apollo prohibits model training on MCP data: training must be off in the AI client. |
| Secrets | Keys only from env vars or a gitignored `.env`; never print or commit them. |

## Workflows

### A. Seed one person
1. **Dedupe in Twenty**: find people by primary email, then LinkedIn; companies by domain (both
   `https://acme.example` and `acme.example` forms).
2. **Market check** on what you already know.
3. If email or title is missing: say "1 credit", then enrich in Apollo (email, LinkedIn URL, or
   name + domain).
4. **Preview** (format below), wait for yes.
5. Create or reuse the company, then create or update the person with `companyId`.
6. Report the Twenty IDs and what came from Apollo vs what was already known.

### B. ICP prospecting into a ranked table, then selective seed
1. Parse the ICP: titles, seniorities, employee ranges, industries, keywords; locations from the market.
2. Apollo people search (free). Show a ranked table **without** emails.
3. User picks rows. Estimate credits, confirm, bulk-enrich in batches of 10.
4. Drop out-of-market rows; dedupe against Twenty; show the preview; seed on yes.
5. Optional, on request: one opportunity per company with owners assigned round-robin from
   `ids.ownerWorkspaceMemberIds`, stage `ids.opportunityStage`. Or an Apollo sequence. Never both
   without asking.

### C. Enrich an existing Twenty contact
Read the person, enrich in Apollo with the identifiers you have, then **fill empty fields only**:
never overwrite a non-empty Twenty value, never write an empty one.

### D. Company only
Apollo company enrichment by domain (1 credit), market check, domain dedupe, preview, create or
fill-empty update.

### E. Segment tagging (optional)
If the workspace has a TEXT custom field for segments (config `mapping.segmentField`), tag new
companies by keyword rules (`mapping.segments`). Never overwrite an existing tag. Prefer a TEXT
field over a SELECT one: unknown SELECT values have broken Twenty views before.

## The preview (required before every write)

```
COMPANIES
  create    alpenrand.example     Alpenrand Logistik
  existing  brightdent.example    Brightdent Clinics    00000000-0000-0000-0000-00000000c001
  hold      helio-de.example      Helio Systems         same name, other domain in CRM: review
PEOPLE
  create  Lena Vogt      lena.vogt@alpenrand.example     alpenrand.example   new
  update  Mara Steiner   mara.steiner@kornfeld.example   kornfeld.example    matched by email (fills jobTitle, city)
  drop    Hugo Marchand  hugo@quaiouest.example          quaiouest.example   out of market: France
  hold    Ira Novak      ira@nimbusbau.example           nimbusbau.example   no country in the data
CREDITS used so far: 6 of 25 cap
```
No yes, no write. The yes covers exactly this table. Dedupe rules behind each action:
[references/dedupe-and-market.md](references/dedupe-and-market.md).

## REST fallback (when MCP is missing)

```bash
B="python ${CLAUDE_SKILL_DIR}/scripts/bridge.py"
$B apollo-search --titles "Head of Operations" --employees "51,200" --out search.json   # free
$B estimate --people 12                                                                  # show the user
$B apollo-enrich --in search.json --first 12 --max-credits 12 --out enriched.json      # spends credits
$B crm-snapshot --out crm.json                                                           # read-only
$B plan --in enriched.json --crm crm.json --out plan.json                                # offline preview
$B apply --plan plan.json            # preview again; then, after the user's yes:  apply --plan plan.json --yes
```
Every network command takes `--dry-run`. `apply` re-checks each company domain and person email live
just before creating, and writes a `plan.applied.json` log with the new IDs.

## Run checklist

```
[ ] credit cap agreed            [ ] market filters on the search
[ ] tool names discovered        [ ] out-of-market dropped before enrich and seed
[ ] credit estimate shown        [ ] Twenty people + companies deduped
[ ] preview shown, yes received  [ ] empty Apollo values never written; non-empty CRM values kept
[ ] sequences/emails untouched unless asked   [ ] report: Twenty IDs, credits used, dropped/held rows
```

## References

- [references/apollo.md](references/apollo.md): read when calling Apollo (MCP capabilities and
  credits, REST endpoints and parameters, plan and key requirements).
- [references/twenty.md](references/twenty.md): read when calling Twenty (MCP modes and tools, REST
  and GraphQL paths, filters, limits, custom fields).
- [references/field-mappings.md](references/field-mappings.md): Apollo fields to Twenty fields.
- [references/dedupe-and-market.md](references/dedupe-and-market.md): exact matching and market rules.
- [references/gotchas.md](references/gotchas.md): traps from real runs.
- `examples/`: a fictional enrichment file and CRM snapshot that exercise every plan action.
