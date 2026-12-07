# Optional module: regional and market analysis

Run it when the product sells into a market whose rules, language, payments or buying habits shape what
must be built: a regulated sector, a right-to-left language, a country with data-residency rules, or public
tenders. It adds one agent to phase 1 and one input to ideation and the roadmap.

**This is not legal advice.** The module flags what to check and with whom; regulations change, and the
owner's counsel decides.

## How the lead runs it

1. At intake, ask which markets matter (countries or regions, sectors, buyer types).
2. In phase 1, spawn one more Agent in the same message as the five auditors: `subagent_type:
   general-purpose`, with the "Agent prompt" below, the market list, and `SKILL_DIR`.
3. Output: `audit-data/regional-analysis.md`, finding IDs `REG-01`..., score "Market fit" 1 to 10.
4. Mark it in scope in `audit-target.md` so ideation, roadmap and the report pick it up.

## Agent prompt

> You analyse how well the product in `audit-data/audit-target.md` fits these markets: <MARKETS>.
> Read `audit-data/vision-components.md`, `<SKILL_DIR>/references/scoring.md` and
> `<SKILL_DIR>/references/regional-market-module.md` (this file) and work through the checklist below.
> Use official sources first (regulators, government portals, standards bodies), then reputable law-firm or
> industry summaries. Every claim gets a URL and the date you checked. Rate each item Meets / Partial / Gap /
> Not applicable / Unknown, with evidence from the product (code, site, other audit files) where you can.
> You may read the other files in `audit-data/` if they exist, but do not wait for them. Write
> `audit-data/regional-analysis.md` in the layer-file format, add "This is not legal advice" at the top, and
> return a summary of under 150 words.

## Checklist (any market)

| Area | What to check |
|---|---|
| Data protection | The national law, regulator, lawful bases, consent, data-subject rights, breach notice, registration duties |
| Data location | Residency rules, cross-border transfer conditions, sector rules for government, health or finance data; where the product's servers and AI vendors actually process data (from `infra-audit.md` and `ai-audit.md`) |
| AI-specific rules | National AI principles, ethics guidance, registration or labelling of AI-generated content, rules for automated decisions |
| Security frameworks | Mandatory controls for vendors to government or critical sectors; certifications buyers ask for |
| Tax and invoicing | E-invoicing mandates, VAT display, invoice language |
| Language and locale | Primary language and script, right-to-left layout, typography, calendars, number and date formats, local terminology, dialect for voice features |
| Payments and identity | Local card schemes, wallets, buy-now-pay-later, national digital identity for sign-in or signing |
| Channels | Messaging apps and app stores people actually use; SMS sender rules |
| Buying | Public tender portals, local-content rules, required registrations, procurement calendars |
| Hosting | Cloud regions in the country, sovereign-cloud offerings, latency from the current region |
| Competitors | Local players the global analysis missed (coordinate with `competitor-analysis.md`) |
| Strategy fit | National programmes and priorities the product can align with in sales material |

## Example: Saudi Arabia and the wider Gulf (checked 2026-12-07)

A starting map, not a conclusion. Verify every line on the regulator's own site before relying on it.

| Area | Starting points |
|---|---|
| Data protection | The Personal Data Protection Law (PDPL), supervised by the Saudi Data and AI Authority (SDAIA, sdaia.gov.sa). It is actively enforced: SDAIA reported enforcement decisions in early 2026. In October 2026 SDAIA consulted on draft amendments to the PDPL Implementing Regulations; check whether they were adopted and what they say about storing data in the Kingdom |
| Data location | A 2024 regulation governs personal data transfers outside the Kingdom (adequacy, safeguards, transfer risk assessment). Overlapping frameworks apply by sector: PDPL, the National Data Management Office (NDMO) standards for government data, the Communications, Space and Technology Commission (CST, formerly CITC) for cloud services, and the central bank (SAMA) for financial services. Practitioners advise meeting the strictest one that applies |
| Security | The National Cybersecurity Authority (NCA, nca.gov.sa) publishes controls that government entities and their suppliers must meet, including the Essential Cybersecurity Controls and Cloud Cybersecurity Controls |
| AI | SDAIA publishes national AI ethics principles and guidance; check for current requirements on generative AI |
| Tax and invoicing | ZATCA e-invoicing (Fatoora) applies to taxpayers issuing invoices in the Kingdom |
| Language | Arabic first, English second for most B2B buyers; full right-to-left layout; Arabic typefaces; Hijri dates where government processes use them; Saudi dialect for voice, Modern Standard Arabic for formal documents |
| Payments and identity | mada (the national debit network), Apple Pay, SADAD for bills, local buy-now-pay-later providers; Nafath for national digital identity in government-adjacent flows |
| Buying | Government tenders run through the Etimad platform; local-content and supplier registration rules apply to public buyers |
| Strategy fit | Vision 2030 programmes and the national data and AI strategy |
| Wider Gulf | Each state has its own data protection law and regulator (for example the UAE federal PDPL); check them one by one rather than assuming one Gulf rule |

Sources used for this example: SDAIA and PDPL enforcement and the October 2026 consultation as summarised by
law firms and practice guides (Chambers Data Protection and Privacy 2026; Clyde & Co, October 2026); the
transfer regulation as summarised by PwC. Re-check on official sites before the audit.
