# Gotchas from real runs

## Setup and connections
- After any MCP config change, **restart the client**; servers only reconnect on start.
- Tool names are not stable across clients (`mcp__apollo__...` vs `apollo__...`). Discover them
  every session; never hard-code.
- Adding the Twenty MCP with an API-key header stores the key in the client's config file. OAuth
  avoids that.
- An env file with two keys on one line (a missing newline) breaks both Apollo and Twenty auth with
  confusing errors. One `KEY=value` per line.
- A self-hosted Twenty whose `SERVER_URL` does not match its public URL breaks the MCP handshake.

## Apollo
- People search is free but returns **no emails or phones** (only `has_email`). Every seed needs an
  enrichment step, and every enrichment needs a credit warning.
- Credits are charged only when data comes back, but plan for the worst case.
- Mobile numbers cost 8 extra credits each and need `webhook_url` or `poll_only=true`; without them
  the API answers with an error. Keep phones off unless asked.
- REST people search needs a key with access to that endpoint (or a master key); the MCP server in
  API-key mode needs a master key. Scoped keys fail with permission errors.
- `organization_locations` matches company **HQ only**, not branch offices. A company with a large
  office in your market but an HQ abroad will be missed by the search filter; `matchOn: either`
  catches it after enrichment only if the person's own country is in market.
- `person_locations` and `organization_locations` are ANDed. Do not pass both unless you mean both.
- City names have spelling variants (Munich / München, Al Khobar / Khobar). Filter at country level,
  or list every variant.
- Rate limits depend on the plan. On `429`, back off; never loop retries on a credit-consuming call.
- MCP sequences live in Apollo. Enrolling into a live sequence can send email at once.

## Twenty
- Filters on per-object MCP tools are top-level arguments, not nested under `filter`. `select` is
  required on many find tools.
- Domains are stored with a protocol (`https://acme.example`); dedupe on the bare domain.
- Prefer TEXT custom fields for Apollo extras; a SELECT field with unknown values broke views.
- The metadata API can answer `Forbidden resource` to an API key whose role cannot edit the data
  model; use the MCP `create_field_metadata` tool or the UI with the right role.
- 100 requests per minute per workspace on the REST API. The fallback script paces writes at about
  0.65 s and waits on `Retry-After`.
- Soft delete is recoverable, but bulk deletes and merges are still writes: preview and confirm.

## Process
- A preview that spends credits is not a preview. In the old helper, "WhatIf" mode still called
  Apollo enrichment. Now `plan` is offline and enrichment is a separate, capped step.
- Finding an existing person and then creating another one anyway is the classic duplicate bug.
  Matches always resolve to `update` or `skip`, never `create`.
- Data protection: enrichment data is personal data (GDPR, and local laws such as Saudi PDPL in the
  Gulf). Seed only what the user has a basis to process, and keep the run log private.
