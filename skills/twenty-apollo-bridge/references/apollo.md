# Apollo.io: MCP and REST (verified 2026-12-07)

Sources: docs.apollo.io (Apollo MCP page, People API Search, People Enrichment, Bulk People
Enrichment, Organization Enrichment, Organization Search) and the `apolloio/apollo-mcp-plugin`
repository. Credit rules depend on your plan; the Apollo usage page is the final word.

## Official MCP server

| | |
|---|---|
| URL | `https://mcp.apollo.io/mcp` |
| Transport | Streamable HTTP |
| Auth | OAuth 2.0 in the browser, scoped to the Apollo user who authorizes. Headless clients may send a **master** API key in `X-Api-Key` (scoped keys get `403 AUTH.AUTHORIZATION.ENDPOINT_ACCESS_DENIED`); API-key calls spend workspace credits. |
| Claude Code | `claude mcp add --transport http apollo https://mcp.apollo.io/mcp`, then `/mcp` and complete OAuth |
| Codex | `[mcp_servers.apollo]` with the URL in `~/.codex/config.toml`, then `codex mcp login apollo` |
| Plugin | `apolloio/apollo-mcp-plugin` adds skills: `prospect`, `enrich-lead`, `sequence-load`, `analytics`, `gtm-strategist` |

Permissions, plan limits and credits follow the logged-in Apollo user. Tool availability varies by
plan, workspace permissions and rollout. Free accounts registered with a personal email cannot use
people or company search and enrichment.

**Model training:** Apollo prohibits AI model training with Apollo MCP data. Confirm training is
off in the AI client before connecting.

### Capabilities and credits (MCP)

| Consumes credits | Free |
|---|---|
| Company search | People search (no emails or phones) |
| Company enrichment (single, bulk) | Contact and account create/update, bulk create, lists |
| Company job postings | Deals and custom objects |
| People enrichment (single, bulk) | Sequences: search, create/update, enroll, remove |
| Assistant tasks (depends on actions) | One-off email sending |
| Google Maps prospecting (when saving companies) | Email accounts, labels, tasks, analytics, usage stats, profile |
| Web and directory research | Conversation search, transcripts (insights cost credits only if AI insights exist) |
| Email and phone validation (batches of up to 10) | |

Apollo recommends requiring approval before any credit-consuming call. This skill does.

## REST (fallback)

Base `https://api.apollo.io/api/v1` · header `x-api-key: $APOLLO_API_KEY` · JSON.

| Job | Call | Credits | Notes |
|---|---|---|---|
| People search | `POST /mixed_people/api_search` | 0 | Params (query string, arrays with `[]`): `person_titles[]`, `person_seniorities[]`, `person_locations[]`, `organization_locations[]`, `organization_num_employees_ranges[]`, `q_organization_domains_list[]`, `q_keywords`, `page`, `per_page`. Returns no emails or phones (`has_email` only). Display limit 50,000 records: 100 per page, 500 pages. Needs a key with access to this endpoint, or a master key. |
| Enrich one person | `POST /people/match` | 1-9 per person | Identify by `id`, `email`, `linkedin_url`, or name + `domain` / `organization_name`. Charged only if data is found; 1 for email or demographics, +8 if a mobile phone is returned. No demographic credit when `match_confidence` is `none`. |
| Enrich up to 10 people | `POST /people/bulk_match` with `{"details": [...]}` | same, per person | Results in `matches`; unmatched entries come back `null`. |
| Enrich a company | `GET /organizations/enrich?domain=acme.example` | 1 per company | Also `linkedin_url`, `website`, `name`. Bulk variant: up to 10 companies per call. |
| Search companies | `POST /mixed_companies/search` | 1 per page (up to 100 results) | `organization_locations[]` / `organization_not_locations[]` match **HQ only**; `q_organization_domains_list[]` takes up to 1,000 bare domains. |

Reveal options on person enrichment:
- `reveal_personal_emails=true` may cost credits; personal emails are not revealed for people in
  GDPR-covered regions.
- `reveal_phone_number=true`, `run_waterfall_email`, `run_waterfall_phone` need either a public
  HTTPS `webhook_url` (results arrive asynchronously) or `poll_only=true`. Sending both
  `webhook_url` and `poll_only=true` returns `400 WEBHOOK_URL_WITH_POLL_ONLY`.

Rate limits depend on the plan; a `429` carries the limit in its message. Back off; never loop
retries on a credit-consuming call.

## Response fields the bridge uses

Person: `id`, `first_name`, `last_name`, `title`, `email`, `email_status`, `linkedin_url`, `city`,
`state`, `country`, `phone_numbers[]` (`sanitized_number`, `type`), `organization{...}`.
Organization: `id`, `name`, `primary_domain`, `website_url`, `linkedin_url`, `street_address`,
`city`, `state`, `postal_code`, `country`, `estimated_num_employees`, `annual_revenue`, `industry`.
Field presence varies by plan and record; treat every field as optional.
