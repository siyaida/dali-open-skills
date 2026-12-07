# Apollo to Twenty field mappings

Applies to data from Apollo MCP enrichment and from REST (`/people/match`, `/people/bulk_match`,
`/organizations/enrich`). Twenty field names are the standard People and Companies fields; custom
fields come from your config. Confirm names in your workspace (Settings → Data model, or the API
Playground) if a write is rejected.

**Never write an empty value. Never overwrite a non-empty Twenty value** (fill-empty policy).

## Person → `people`

| Twenty field | Apollo source | Notes |
|---|---|---|
| `name.firstName` / `name.lastName` | `first_name` / `last_name` | |
| `emails.primaryEmail` | `email` | Lower-cased. Search results have no email; enrich first. |
| `emails.additionalEmails` | `personal_emails[]` | Only if the user asked for personal emails (costs credits, not returned in GDPR regions). |
| `jobTitle` | `title` | |
| `linkedinLink.primaryLinkUrl` | `linkedin_url` | Dedupe on the normalized form (no protocol, no `www.`, no trailing slash). |
| `city` | `city` | |
| `phones.primaryPhoneNumber` | first `phone_numbers[].sanitized_number` | **Off by default** (`mapping.mapPhones`). Newer Twenty versions split the number from `primaryPhoneCallingCode` / `primaryPhoneCountryCode`; check your schema before turning it on. |
| `companyId` | resolved from `organization.primary_domain` | Company is created or found first. |
| `avatarUrl` | `photo_url` | Not mapped by default. |

## Organization → `companies`

| Twenty field | Apollo source | Notes |
|---|---|---|
| `name` | `name` | |
| `domainName.primaryLinkUrl` | `primary_domain`, else `website_url` | Stored as `https://<bare domain>`; matched on the bare domain. |
| `linkedinLink.primaryLinkUrl` | `linkedin_url` | |
| `address.addressStreet1` | `street_address` | |
| `address.addressCity` / `addressState` / `addressPostcode` / `addressCountry` | `city` / `state` / `postal_code` / `country` | Country is also what the market check reads. |
| `employees` | `estimated_num_employees` | Integer. |
| `annualRevenue.amountMicros` + `currencyCode` | `annual_revenue` × 1,000,000 | Currency from `mapping.revenueCurrency` (Apollo reports USD). |
| `accountOwnerId` | not mapped | Assign from `ids.ownerWorkspaceMemberIds` (round-robin) only if the user asks. |
| `<segmentField>` (custom, TEXT) | keyword rules on name, industry, domain | Only on new companies; never overwrite an existing tag. |

## Example

Apollo (simplified):
```json
{"person": {"first_name": "Lena", "last_name": "Vogt", "title": "Head of Operations",
  "email": "lena.vogt@alpenrand.example", "linkedin_url": "https://www.linkedin.com/in/lena-vogt-demo/",
  "city": "Munich", "country": "Germany",
  "organization": {"name": "Alpenrand Logistik", "primary_domain": "alpenrand.example",
    "city": "Munich", "country": "Germany", "estimated_num_employees": 140, "annual_revenue": 21000000}}}
```
Twenty company, then person:
```json
{"name": "Alpenrand Logistik", "domainName": {"primaryLinkUrl": "https://alpenrand.example"},
 "address": {"addressCity": "Munich", "addressCountry": "Germany"}, "employees": 140,
 "annualRevenue": {"amountMicros": 21000000000000, "currencyCode": "USD"}}
```
```json
{"name": {"firstName": "Lena", "lastName": "Vogt"}, "emails": {"primaryEmail": "lena.vogt@alpenrand.example"},
 "jobTitle": "Head of Operations", "linkedinLink": {"primaryLinkUrl": "https://www.linkedin.com/in/lena-vogt-demo/"},
 "city": "Munich", "companyId": "<id of the company above>"}
```
