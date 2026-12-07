# Twenty-Apollo Bridge
> An ideal-customer profile or a contact goes in; deduped, market-checked people and companies in Twenty CRM, linked to each other, come out, after you approve a preview and a credit estimate.

Pushing Apollo leads into a CRM goes wrong in three predictable ways: credits get burned enriching
people outside the market you sell to, the same person or company is created twice, and "preview"
modes quietly call paid APIs. This skill works MCP-first with both vendors' official servers,
enforces a configurable default market before any credit is spent, dedupes against the CRM, and
shows an exact preview before every write.

## What you get

| Output | Where |
|---|---|
| Ranked prospect table from Apollo search (free, no emails yet) | in chat |
| Credit estimate against your per-run cap, before any enrichment | in chat |
| Preview: each company and person as create / update / existing / skip / drop / hold, with reasons | in chat (and `plan.json` in fallback mode) |
| People and companies in Twenty, linked, with empty fields filled and nothing overwritten | your Twenty workspace |
| Run summary: Twenty IDs, credits used, dropped and held rows | in chat (and `plan.applied.json`) |

## Example

> "Find heads of operations at logistics companies with 50-200 people in our market and add the
> best twelve to Twenty."

With the market set to Germany, Austria and Switzerland in `bridge.config.json`, the agent searches
Apollo with HQ filters (free), shows a ranked table, and estimates 12 credits against a cap of 25.
You pick twelve. It enriches them, drops one person whose company turned out to be French, holds one
with no country data, matches one existing contact by email (filling only her empty job title), and
shows the preview. On your yes it creates the companies, then the people with their `companyId`, and
reports the new Twenty IDs and 11 credits used.

## Requirements

- A Twenty CRM workspace (cloud or self-hosted) and an Apollo.io plan with credits.
- Preferred: Apollo MCP (`https://mcp.apollo.io/mcp`, OAuth) and Twenty MCP (`https://<workspace>/mcp`,
  OAuth or API key) connected in Claude Code.
- Fallback: Python 3.10+ (standard library only) with `APOLLO_API_KEY` and `TWENTY_API_KEY`.
- Cost: Apollo credits only (search 0; enrichment 1 per person found, more for mobile numbers).

## Install

```
/plugin install growth-and-ops@dali-open-skills
```
Manual: copy `skills/twenty-apollo-bridge` to `~/.claude/skills/`. Then copy
`bridge.config.example.json` to `bridge.config.json` in your working folder and fill it in.

## How it works

```
CONFIG        SEARCH (free)       ESTIMATE + CAP     ENRICH (credits)      PLAN (offline)          APPLY
market, URL -> market filters  -> you confirm    -> out-of-market      -> dedupe vs CRM,        -> companies first,
caps, IDs      ranked table       the spend         rows skipped          fill-empty, preview     then people; live
                                                                          you say yes             re-check; IDs logged
```
MCP first; `scripts/bridge.py` (`apollo-search`, `estimate`, `apollo-enrich`, `crm-snapshot`,
`plan`, `apply`) when a server is missing. Every network command has `--dry-run`; `apply` needs `--yes`.

## Gotchas it already knows

- People search never returns emails; every seed needs a paid enrichment step, so warn first.
- Filter on the market before enriching, and drop out-of-market rows again before seeding.
- `organization_locations` matches company HQ only; person and company location filters are ANDed.
- Never match companies by name alone; hold same-name, different-domain cases for review.
- A found duplicate must become update or skip, never a second create.
- Never overwrite a non-empty CRM value with Apollo data, and never write empty values.
- Mobile reveal costs 8 extra credits and needs a webhook or `poll_only`; off by default.
- Twenty REST allows about 100 requests a minute; TEXT custom fields are safer than SELECT.

## Limits

- One direction: Apollo into Twenty. It does not sync Twenty changes back to Apollo.
- Sequences and email sending stay in Apollo and only run on explicit request.
- Dedupe cannot see job changes (old email in the CRM, new one in Apollo) or companies with
  several domains; the preview is where you catch those.
- Workspace-specific custom fields and opportunity pipelines are configured by you, not discovered.

## Origin

Distilled from real seeding and enrichment runs between Apollo and a self-hosted Twenty workspace.
Examples use the fictional brand Lumora and invented companies on `.example` domains.
