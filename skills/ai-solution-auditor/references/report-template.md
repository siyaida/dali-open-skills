# Final report template

The report-writer fills this in. Keep the order. Main body: 8 to 15 pages; the executive summary fits on
one page. Every recommendation cites IDs; every external fact keeps its "checked on" date.
`scripts/check_audit.py --phase final` checks the required headings, the vision components and the IDs.

```markdown
# AI Solution Audit: <Product>

**Date:** YYYY-MM-DD · **Environment:** production | staging · **Prepared for:** <role, not a person's name>
**Assessed layers:** website, back office, infrastructure, AI, competitors (+ regional) · **Not assessed:** <list or "none">

## Executive summary

- **Overall health: X.X / 10** across N assessed layers (not assessed: <list>).
- **Vision: A of B components exist today, C partly, D not at all.**
- <Three plain sentences: what the product is, the state it is in, what the plan achieves.>
- **Fix first** (fast-track): <ID: one line> ×3
- **Biggest opportunities:** <ID: one line> ×3
- **The plan:** <phases, duration, cost range, what the owner gets at the end>

## Scope and method

| Layer | Assessed | How | Limits |
|---|---|---|---|
| Website | Yes | Lighthouse 13 (lab), PageSpeed field data, manual review | Field data only for the home page |
| Back office | Yes | Read-only walkthrough, test tenant | No changes made, so approval flows judged from screens |
| Infrastructure | Yes | Read-only snapshot over SSH (sections, sudo yes/no) | Cloud firewall not visible |
| AI layer | Yes | Code review + N live probes on staging | Token volumes estimated |
| Competitors | Yes | Public sources, checked on YYYY-MM-DD | Pricing behind sales calls not visible |

## Health scorecard

| Layer | Dimension | Score | Status | Key finding |
|---|---|---|---|---|
| Website | Performance | 5/10 | Yellow | WEB-01 |
| ... | | | | |
| **Overall** | | **X.X** | | |

Not assessed rows show "n/a" and Grey, and are left out of the overall score.

## Vision gap analysis

Every component from `vision-components.md`, exact names:

| Vision component | Exists today | Gap | Effort | Evidence | Competitors with it | Planned in |
|---|---|---|---|---|---|---|

## Findings by layer

### Website
Scores line, then Critical and High findings (ID, finding, evidence, fix, effort). Medium and Low: count
and a pointer to `audit-data/website-audit.md`.

### Back office
### Infrastructure
### AI layer
Also: model inventory summary, eval coverage table, injection surface summary, retention table, cost now vs
after recommendations (prices checked on YYYY-MM-DD).
### Competitive landscape
### Regional analysis (only if the module ran)

## Prioritised backlog

1. Fast-track (not scored): <ID, one line, why it cannot wait>
2. Top 10 scored ideas: | Rank | ID | Idea | Score | Serves |
3. Won't do, with reasons

## Roadmap

### Phases
Phase 0 to 4: goal, items (RM IDs), duration, people, cost range.

### Vision Achievement Tracker
| Vision component | Roadmap items | Phase | Target date | Depends on | Success metric |

### Timeline
ASCII Gantt or month table.

### Risk register
| Risk | Likelihood | Impact | Mitigation | Owner role | Items |  (at least 5 rows)

### Success metrics
| Metric | Baseline (from audit) | Target | Check on |

## Recommendations

### Must do (Phase 0 and 1)
- <recommendation> (WEB-01, RM-03)
### Should do (Phase 2 and 3)
### Could do (Phase 4)
### Not recommended
- <idea considered and rejected, and why> (IDEA-12)

## Questions for the owner

Open questions whose answers change the plan, each with the decision it unblocks.

## Appendix A: All findings
| ID | Layer | Severity | Finding | Status in plan |

## Appendix B: Scored ideas (full RICE + AI + vision table)
## Appendix C: Server summary (OS, sizes, services, ports; no full IP addresses)
## Appendix D: Sources and check dates
## Appendix E: Method, agents and data handling
Which agents ran, what each could access, what was redacted, where `audit-data/` is kept.
```

## Writing rules

- First two pages for executives: plain words, consequences, money and time. Jargon goes to the appendices.
- Status words, not colour alone: Green, Yellow, Red, Grey (not assessed).
- Same numbers as the source files. If two files disagree, say so instead of picking one.
- No secrets, passwords, tokens, full IP addresses, personal names or customer records.
- The report is confidential to the owner: it maps their weaknesses. Say so on the first line if it will be shared.
