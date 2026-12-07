# Roadmap: Fieldnote
Date: 2026-12-07 · Assessed by: roadmap-architect · Team assumed: 4 engineers, 1 designer

## Executive summary
Fieldnote's drafting works and its Arabic angle is unique, but a database open to the internet, untested
backups and AI data terms that break its own promise must be fixed first. With evals in place by month 1,
the team can safely cut AI costs and build the vision in months 2 to 5. By month 6 all seven vision
components are live or in beta.

## Phases
- **Phase 0 (weeks 1-2)**: RM-01 close the database port, RM-02 off-site backups and a restore test, RM-03 billed AI keys and an honest retention statement, RM-04 injection hardening
- **Phase 1 (month 1)**: RM-05 eval sets, RM-06 caching and model switch, RM-07 monitoring and alerts
- **Phase 2 (months 2-3)**: RM-08 Arabic editor and bilingual export, RM-09 audit log and reviewer workflow, RM-10 tenant-filtered retrieval with won-bid boosting
- **Phase 3 (months 4-5)**: RM-11 compliance matrix extraction, RM-12 SSO, RM-13 answer quality score
- **Phase 4 (month 6+)**: RM-14 usage metering and billing

### RM-01 Close the database port
- Phase: 0 · Priority: Critical · Effort: S · From: INF-01
- Success metric: 0 database ports published on 0.0.0.0 in the next snapshot

### RM-05 Eval sets
- Phase: 1 · Priority: High · Effort: M · From: IDEA-01, AI-02
- Success metric: 120 drafting, 300 classification and 40 injection cases run on every change

## Vision Achievement Tracker
| Vision component | Roadmap items | Phase | Target date | Depends on | Success metric |
|---|---|---|---|---|---|
| Arabic-first drafting | RM-08 | 2 | 2027-03 | RM-05 | 95% of Arabic editor views pass the right-to-left checklist |
| Learning knowledge base | RM-10 | 2 | 2027-03 | RM-05 | Won-bid answers in the top 3 for 70% of eval questions |
| Reviewer workflow | RM-09 | 2 | 2027-03 | RM-01 | 90% of exported tenders fully approved |
| Compliance matrix extraction | RM-11 | 3 | 2027-05 | RM-05 | 85% requirement recall on 30 labelled tenders |
| Enterprise SSO | RM-12 | 3 | 2027-05 | RM-01, RM-09 | 3 enterprise tenants on SSO |
| Answer quality score | RM-13 | 3 | 2027-05 | RM-05 | Score agrees with reviewer approval 80% of the time |
| Usage-based billing | RM-14 | 4 | 2027-07 | RM-09 | Metered invoices for 100% of tenants over plan |

## Resources and cost
| Phase | People | Cost range (people + services) |
|---|---|---|
| 0 | 2 engineers, 2 weeks | USD 8k to 12k |
| 1 | 3 engineers, 4 weeks | USD 25k to 35k |
| 2 | 4 engineers + designer, 8 weeks | USD 70k to 90k |
| 3 | 4 engineers, 8 weeks | USD 65k to 85k |
| 4 | 2 engineers, 4 weeks | USD 15k to 25k |

## Risk register
| Risk | Likelihood | Impact | Mitigation | Owner role | Items |
|---|---|---|---|---|---|
| Database already accessed | Low | High | Rotate credentials, review Postgres logs | Engineering lead | RM-01 |
| Evals slip, model switch delayed | Medium | Medium | Start with 40 cases per feature, grow weekly | AI engineer | RM-05 |
| Arabic work starves other phases | Medium | Medium | Ring-fence the designer for Phase 2 | Product lead | RM-08 |
| SSO deals need it sooner | Medium | High | Offer an SSO beta to one design partner in Phase 2 | Product lead | RM-12 |
| AI cost rises with growth | Medium | Medium | Caching, batch only for non-confidential jobs, per-tenant quotas | AI engineer | RM-06 |

## Timeline
```
Phase 0 ██
Phase 1   ████
Phase 2       ████████
Phase 3               ████████
Phase 4                       ████
        Dec  Jan  Feb  Mar  Apr  May  Jun  Jul
```

## Success metrics
| Metric | Baseline | Target | Check on |
|---|---|---|---|
| Mobile LCP p75 (home) | 3.9 s | 2.5 s or less | 2027-02 |
| AI cost per drafted section | estimated USD 0.045 | USD 0.025 or less | 2027-01 |
| Overall health score | 5.1 | 7.0 or more | 2027-06 re-audit |
