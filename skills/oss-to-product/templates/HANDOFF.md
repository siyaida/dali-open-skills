# {{PRODUCT_NAME}} - handoff

Last updated {{DATE}}. Upstream {{UPSTREAM_NAME}} at {{UPSTREAM_SHA}}.

## The four bars

| Bar | Status | Evidence |
|---|---|---|
| Runs | {{RUNS_STATUS}} | `evidence/` {{RUNS_EVIDENCE}} |
| Legal to resell | {{LEGAL_STATUS}} | `NOTICE`, `docs/LICENSING.md`, licence scan of {{DATE}} |
| Vendor product at runtime | {{BRAND_STATUS}} | `evidence/login.png`, brand scan clean |
| Sellable | {{SELL_STATUS}} | README, `docs/pack/`, site {{SITE_URL_OR_NOT_DEPLOYED}}, deck, repo {{REPO_URL}} |

## Licence position

{{LICENCE_POSITION}}  <!-- One paragraph. Quote any rider. Record the user's decision and date. -->

## Demo script (10 minutes)

1. `demo-up` - wait for "ready".
2. Open {{DEMO_URL}}; show the login page (vendor brand).
3. Sign in with the {{EMULATOR_OR_TENANT}}; show the consent screen.
4. {{FLOW_STEP}}
5. Close on the "Source" link and the licensing page.

Say clearly when the demo uses an emulator instead of a real tenant.

## Proven vs needs real credentials

| Proven here | Needs the client's credentials |
|---|---|
| {{PROVEN_1}} | {{NEEDS_1}} |

## Honesty guardrails (do not regress)

- "Built on the open-source {{UPSTREAM_NAME}}" appears on the site, deck and README.
- No compliance badges, awards, testimonials or numbers that belong to the upstream.
- Safety claims are policy, not physics.
- Prices are indicative and subject to scoping.
- Roadmap items say "roadmap only, not built, scoped separately".

## Open items

- {{OPEN_ITEM}}
