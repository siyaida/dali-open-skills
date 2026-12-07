# Dedupe and market rules

These are the rules `bridge.py plan` implements, and the rules to follow by hand when working
through the MCP servers. Every row ends in exactly one action: `create`, `update`, `existing`,
`skip`, `drop` or `hold`.

## Normalization (always compare normalized values)

| Value | Normalized form |
|---|---|
| Domain | lower case; strip protocol, `www.`, path, query, port, leading `@`, trailing dot (`https://www.Acme.example/about` → `acme.example`) |
| LinkedIn URL | lower case; strip protocol, `www.` or country prefix, query, fragment, trailing slash (`linkedin.com/in/lena-vogt-demo`) |
| Email | trimmed, lower case |
| Person name | Unicode-normalized, accents removed, spaces collapsed, case-folded |

## Company matching (in order)

1. Normalized **domain** equals a CRM company's normalized `domainName.primaryLinkUrl`.
   Search both stored forms (`https://acme.example`, `acme.example`) with `ilike`, then compare exactly.
2. Normalized company **LinkedIn URL**.
3. **Never by name alone.** If only the name matches (different or missing domain), the company goes
   to `hold` for the user to review, and so do its people. Name matches across subsidiaries and
   country branches produce wrong merges.

## Person matching (in order)

1. **Email** against the CRM's primary and additional emails.
2. **LinkedIn URL**.
3. **Full name + employer domain** (both must match).

On a match, `dedupe.onMatch` decides:
- `fill-empty` (default): `update` with only the fields that are empty in the CRM; also link the
  company if the person has none. Nothing new → `skip`.
- `skip`: leave the CRM record untouched.

## Inside one batch

- The same Apollo ID, email or LinkedIn URL twice → the second is `skip` ("duplicate in this input").
- Several people at one new company → the company is created once and all of them link to it.

## Identity and market holds

- No email and no LinkedIn URL → `hold` ("no stable identity"). Enrich first, or leave it out.
- Market verdict from `market.matchOn` (`either` by default: person country **or** company country in
  `market.countries`; `person`, `organization`, `both` also available). With `market.cities` set, the
  person's or company's city must match a city or one of its aliases (`cityAliases`, e.g.
  `"Munich": ["München"]`; transliterated names such as Al Khobar / Khobar need both spellings).
- Out of market → `drop`, and the row was never enriched if the country was known at search time.
- No country at all → `hold` (`market.unknownCountry: "hold"`).
- `--include-out-of-market` exists only for runs where the user explicitly expanded the market; say so
  in the run summary.

## At write time

`apply` repeats the cheapest checks live right before each create: company by domain, person by
email. A record that appeared since the snapshot becomes "existed at apply time" and is linked, not
duplicated. Twenty's own `merge_records` (MCP) can clean up older duplicates, with the user's OK.

## What this does not catch

- People who changed employer (old email in the CRM, new one from Apollo): they show up as `create`.
  Scan the preview for familiar names.
- Companies with several domains (`acme.example` vs `acme-group.example`): they look like two
  companies. Add the alternate domain to the CRM record when you find one.
