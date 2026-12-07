# Ideation results: Fieldnote
Date: 2026-12-07 · Assessed by: ideation-strategist · Layers assessed: website, back office, infra, AI, competitors

## 1. Vision Reflection Table
| Vision component | Exists today | Evidence | Gap | Effort | Competitors with it | Blockers |
|---|---|---|---|---|---|---|
| Arabic-first drafting | Partial | WEB-02, CMP-02 | Medium | M | none | WEB-02 |
| Learning knowledge base | Partial | AI-07 | Medium | M | A | AI-02, AI-07 |
| Compliance matrix extraction | No | CMP-01 matrix | Far | L | A, B | AI-02 |
| Answer quality score | No | AI-02, CMP-03 | Far | L | A, C | AI-02 |
| Reviewer workflow | No | BO-01, BO-02 | Medium | M | A, B, C | BO-01 |
| Enterprise SSO | No | CMP-01 | Medium | L | A, B, C | INF-01 |
| Usage-based billing | No | BO-03 | Medium | M | B | BO-03 |

## 2. Fast-track (not scored)
- INF-01 Postgres reachable from the internet
- INF-02 Backups not off-site and never restored
- AI-03 Tender content on an unpaid Gemini key
- AI-04 Retention promise does not match the architecture
- AI-01 Indirect prompt injection works

## 3. Scored ideas
Score = (Reach × Impact × Confidence × AI value × Vision) / (Effort × 100)

| ID | Idea | R | I | C | E | AI | V | Score | Serves |
|---|---|---|---|---|---|---|---|---|---|
| IDEA-01 | Eval sets for drafting, classification and injection | 10 | 8 | 9 | 3 | 9 | 8 | 172.8 | Answer quality score, AI-02 |
| IDEA-02 | Arabic editor and bilingual export | 6 | 8 | 8 | 4 | 6 | 10 | 57.6 | Arabic-first drafting, WEB-02 |
| IDEA-03 | Prompt caching and the Sonnet 5.5 switch | 10 | 5 | 8 | 2 | 7 | 4 | 56.0 | AI-05, AI-06 |
| IDEA-04 | Audit log plus reviewer role and approvals | 7 | 7 | 8 | 4 | 3 | 9 | 26.5 | Reviewer workflow, BO-01 |
| IDEA-05 | Compliance matrix extraction | 8 | 8 | 6 | 6 | 9 | 9 | 51.8 | Compliance matrix extraction |
| IDEA-06 | Won-bid boosting in retrieval | 8 | 6 | 6 | 3 | 8 | 9 | 69.1 | Learning knowledge base, AI-07 |
| IDEA-07 | SAML and OIDC per tenant | 5 | 9 | 9 | 6 | 2 | 9 | 12.2 | Enterprise SSO, CMP-01 |
| IDEA-08 | Per-tenant usage metering, then billing | 10 | 6 | 7 | 5 | 3 | 8 | 20.2 | Usage-based billing, BO-03 |

## 4. Backlog
- **Fast-track**: INF-01, INF-02, AI-03, AI-04, AI-01
- **Must do**: IDEA-01, IDEA-06, IDEA-02, IDEA-03
- **Should do**: IDEA-05, IDEA-04, IDEA-07 (scores low on AI value, kept because CMP-01 shows SSO is table stakes for enterprise deals)
- **Could do**: IDEA-08

## 5. Won't do
- A mobile app: no evidence of demand in the audits; bid writing happens on desktops.

## 6. Unknowns that change the ranking
- Real token volumes (AI audit has estimates only)
