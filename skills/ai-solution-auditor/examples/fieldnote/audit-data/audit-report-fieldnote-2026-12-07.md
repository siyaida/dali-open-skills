# AI Solution Audit: Fieldnote

> Trimmed example. A real report runs 8 to 15 pages; sections marked "(trimmed)" are shortened here.
> Fieldnote is a fictional product.

**Date:** 2026-12-07 · **Environment:** production (read-only) and staging · **Prepared for:** the product lead
**Assessed layers:** website, back office, infrastructure, AI, competitors · **Not assessed:** regional analysis (owner's choice)

Confidential: this report maps weaknesses in a live system.

## Executive summary

- **Overall health: 5.1 / 10** across 5 assessed layers.
- **Vision: 0 of 7 components exist today, 2 partly, 5 not at all.**
- Fieldnote drafts good tender answers and owns an open niche: no competitor offers Arabic-first drafting.
  But the production database is reachable from the internet, backups have never been restored, and the AI
  set-up breaks the data promise made to customers. Fixing those takes two weeks; with evals in place by
  month 1, the team can cut AI cost by about a third and ship all seven vision components by month 6.
- **Fix first:** INF-01 database open to the internet · AI-03 tender content on an unpaid AI key · AI-04 retention promise not kept
- **Biggest opportunities:** IDEA-01 eval sets (unlock every AI change) · IDEA-06 won-bid boosting · IDEA-02 Arabic editor (CMP-02: open space)
- **The plan:** five phases over six months, about USD 180k to 250k in people and services, ending with SSO,
  approvals, compliance matrices and quality scores live (RM-01 to RM-14).

## Scope and method

| Layer | Assessed | How | Limits |
|---|---|---|---|
| Website | Yes | PageSpeed field data, Lighthouse 13 lab runs, manual review | No field INP for the app |
| Back office | Yes | Read-only walkthrough in a test tenant | Approval and export flows not run |
| Infrastructure | Yes | Read-only snapshot over SSH, sudo approved, no deep scans | Cloud firewall not visible |
| AI layer | Yes | Code review, 9 staging probes (cap 20) | Token volumes estimated |
| Competitors | Yes | Public pages, checked 2026-12-07 | Sales-only prices unknown |

## Health scorecard

| Layer | Score | Status | Key findings |
|---|---|---|---|
| Website | 6.0 | Yellow | WEB-01, WEB-02 |
| Back office | 5.0 | Yellow | BO-01 |
| Infrastructure | 4.0 (capped: open Critical) | Red | INF-01, INF-02 |
| AI layer | 4.5 | Red | AI-01, AI-02, AI-03, AI-04 |
| Competitive position | 6.0 | Yellow | CMP-01, CMP-02 |
| Regional | n/a | Grey | Not assessed |
| **Overall** | **5.1** | **Yellow** | |

## Vision gap analysis

| Vision component | Exists today | Gap | Effort | Evidence | Competitors with it | Planned in |
|---|---|---|---|---|---|---|
| Arabic-first drafting | Partial | Medium | M | WEB-02, CMP-02 | none | RM-08, Phase 2 |
| Learning knowledge base | Partial | Medium | M | AI-07 | A | RM-10, Phase 2 |
| Reviewer workflow | No | Medium | M | BO-01 | A, B, C | RM-09, Phase 2 |
| Compliance matrix extraction | No | Far | L | CMP-01 | A, B | RM-11, Phase 3 |
| Enterprise SSO | No | Medium | L | CMP-01 | A, B, C | RM-12, Phase 3 |
| Answer quality score | No | Far | L | AI-02, CMP-03 | A, C | RM-13, Phase 3 |
| Usage-based billing | No | Medium | M | BO-03 | B | RM-14, Phase 4 |

## Findings by layer (trimmed)

### Infrastructure
| ID | Severity | Finding | Fix | Effort |
|---|---|---|---|---|
| INF-01 | Critical | Postgres published on all interfaces through Docker, which bypasses the host firewall | Bind to 127.0.0.1, rotate credentials | S |
| INF-02 | High | Backups on the same disk, never restored | Off-site encrypted copies, quarterly restore test | S |

### AI layer
Model inventory: drafting and bulk drafting on `claude-sonnet-4-6` (Anthropic API and Batch API),
classification on `gemini-2.5-flash-lite` (unpaid project), embeddings on `text-embedding-3-small`.
No evals exist for any feature (AI-02). Prices checked 2026-12-07.

| ID | Severity | Finding |
|---|---|---|
| AI-01 | High | A benign canary instruction hidden in a test tender PDF was followed in 3 of 3 runs (OWASP LLM01) |
| AI-03 | High | Confidential tender text goes to an AI key under unpaid terms (may be used to improve products, human review) |
| AI-04 | High | "Never stored by AI vendors" is not true while bulk drafting uses a batch endpoint with 29-day retention |
| AI-06 | Medium | Moving drafting to `claude-sonnet-5-5` saves about 13% on the same text, an estimated 30-45% with caching (AI-05), once AI-02 evals pass |

Website, back office and competitor findings: see `website-audit.md`, `backoffice-audit.md` and `competitor-analysis.md`.

## Prioritised backlog

1. Fast-track (not scored): INF-01, INF-02, AI-03, AI-04, AI-01
2. Top scored ideas: IDEA-01 (172.8), IDEA-06 (69.1), IDEA-02 (57.6), IDEA-03 (56.0), IDEA-05 (51.8)
3. Won't do: a mobile app (no demand in the evidence)

## Roadmap

Phase 0 (weeks 1-2): RM-01 to RM-04 · Phase 1 (month 1): RM-05 to RM-07 · Phase 2 (months 2-3): RM-08 to RM-10 ·
Phase 3 (months 4-5): RM-11 to RM-13 · Phase 4 (month 6+): RM-14

### Vision Achievement Tracker

| Vision component | Roadmap items | Phase | Target date | Success metric |
|---|---|---|---|---|
| Arabic-first drafting | RM-08 | 2 | 2027-03 | 95% of Arabic editor views pass the right-to-left checklist |
| Learning knowledge base | RM-10 | 2 | 2027-03 | Won-bid answers in the top 3 for 70% of eval questions |
| Reviewer workflow | RM-09 | 2 | 2027-03 | 90% of exported tenders fully approved |
| Compliance matrix extraction | RM-11 | 3 | 2027-05 | 85% requirement recall on 30 labelled tenders |
| Enterprise SSO | RM-12 | 3 | 2027-05 | 3 enterprise tenants on SSO |
| Answer quality score | RM-13 | 3 | 2027-05 | Agrees with reviewer approval 80% of the time |
| Usage-based billing | RM-14 | 4 | 2027-07 | Metered invoices for 100% of tenants over plan |

### Risk register

| Risk | Likelihood | Impact | Mitigation | Items |
|---|---|---|---|---|
| Database already accessed | Low | High | Rotate credentials, review logs | RM-01 |
| Evals slip, model switch delayed | Medium | Medium | Start with 40 cases per feature | RM-05 |
| Arabic work starves other phases | Medium | Medium | Ring-fence the designer | RM-08 |
| SSO deals need it sooner | Medium | High | SSO beta with one design partner | RM-12 |
| AI cost rises with growth | Medium | Medium | Caching, quotas, batch only for non-confidential jobs | RM-06 |

## Recommendations

### Must do (Phase 0 and 1)
- Close the database port and rotate its credentials today (INF-01, RM-01).
- Move classification to a billed AI project and correct the retention statement (AI-03, AI-04, RM-03).
- Build eval sets before any prompt or model change (AI-02, IDEA-01, RM-05).

### Should do (Phase 2 and 3)
- Fix the Arabic editor and lead sales with Arabic-first drafting (WEB-02, CMP-02, RM-08).
- Ship approvals with an audit log, then SSO (BO-01, CMP-01, RM-09, RM-12).

### Could do (Phase 4)
- Usage-based billing once metering exists (BO-03, RM-14).

### Not recommended
- A mobile app (IDEA backlog "Won't do").

## Questions for the owner

- Is there a cloud firewall in front of the server? (decides INF-01 urgency)
- Can you share last month's AI usage export? (turns cost estimates into measurements)

## Appendix (trimmed)
All findings, scored ideas, server summary and sources are in the files next to this report.
