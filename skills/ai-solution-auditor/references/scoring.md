# Scoring, severity and the layer-file format

Every agent uses these scales, so the scorecard adds up and the report can trace each recommendation back
to a finding.

## Health score (per dimension, 1 to 10)

| Score | Status | Meaning |
|---|---|---|
| 9 to 10 | Green | Strong. Nothing material to fix. |
| 7 to 8 | Green | Sound, with Medium or Low findings only. |
| 5 to 6 | Yellow | Works, but at least one High finding or several Mediums. |
| 3 to 4 | Red | At least one Critical, or several Highs. Fix before scaling. |
| 1 to 2 | Red | Broken or dangerous. |
| n/a | Grey | **Not assessed.** Out of scope or blocked. Never a 0, never a 10. |

A layer score is the mean of its dimension scores to one decimal, then capped: a layer with an open
Critical finding scores at most 4.0. The overall score is the mean of the assessed layers only; the report states how
many layers that covers.

## Severity (per finding)

| Severity | Use it when | Examples |
|---|---|---|
| **Critical** | Active risk of breach, data loss, legal exposure or outage now | Database reachable from the internet; secrets in the public front end; backups absent |
| **High** | Serious weakness that will hurt soon or blocks a key goal | No eval set before a model migration; tenant data mixed in one RAG index without filters; LCP 4 s on mobile |
| **Medium** | Real cost or friction, not urgent | No prompt caching on a long repeated prefix; missing bulk export |
| **Low** | Polish and hygiene | Inconsistent button labels; verbose log lines |

Rate severity by consequence, not by how hard it is to fix.

## Finding IDs

`WEB-` website, `BO-` back office, `INF-` infrastructure, `AI-` AI layer, `CMP-` competitors,
`REG-` regional module, `IDEA-` ideation, `RM-` roadmap. Two digits: `AI-03`. IDs never change once written.

## Layer-file format (phase 1 agents)

```markdown
# <Layer> audit: <Product>
Date: YYYY-MM-DD · Environment: production | staging · Assessed by: <agent name>

## Scores
| Dimension | Score | Status | One-line reason |
|---|---|---|---|
| Performance | 5/10 | Yellow | Mobile LCP 3.9 s (field, p75) |

## Findings
| ID | Severity | Finding | Evidence | Recommended fix | Effort |
|---|---|---|---|---|---|
| WEB-01 | High | ... | URL, measured value, file:line | ... | S / M / L / XL |

## Details
(one short subsection per Critical or High finding, if the table cell is not enough)

## Not assessed
- <what, and why: out of scope / no access / needs consent>

## Questions for the owner
- <question, and the decision it unblocks>

## Raw data
- audit-data/raw/<files>
```

Effort: S under 1 week, M 1 to 2 weeks, L 2 to 4 weeks, XL more than a month (one engineer-equivalent).

## Evidence rules

- A finding without evidence is an opinion; label it "Observation" and keep it out of the scorecard.
- Measured beats estimated. Field data beats lab data. Say which one you have.
- External facts (prices, competitor features, regulations) carry the date you checked and a URL.
- Never paste secrets, passwords, tokens, full IP addresses or personal data into evidence.

## RICE + AI value + vision alignment (ideation)

Score each idea from 1 to 10 on:

- **Reach**: share of users or operators affected.
- **Impact**: how much it moves their outcome (or revenue, or risk).
- **Confidence**: how sure the evidence makes you (low when it rests on guesses).
- **Effort**: 1 is days, 10 is quarters.
- **AI value**: how much AI is the mechanism that makes the idea work (5 means neutral, not "bad").
- **Vision**: how directly it serves a component in `vision-components.md` (5 means neutral).

```
Score = (Reach × Impact × Confidence × AI value × Vision) / (Effort × 100)
```

Dividing by 100 only keeps the numbers readable; the ranking is what matters. A low AI value can sink a
plain but necessary feature (SSO, billing). When a competitor finding shows it is table stakes, keep it in
"Should do" and say why, rather than letting the score bury it.

**Fast-track rule.** Critical and High risk findings (security, data loss, legal, outage) are not scored.
They go first, whatever an idea's score is. Without this rule, AI value and vision alignment push essential
fixes to the bottom.
