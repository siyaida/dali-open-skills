# Competitor analysis: Fieldnote
Date: 2026-12-07 · Sources: public websites and pricing pages, checked 2026-12-07 · Assessed by: competitor-analyst

Competitors are anonymised in this example as A, B and C (two direct tender-response platforms and one
general proposal tool).

## Scores
| Dimension | Score | Status | One-line reason |
|---|---|---|---|
| Competitive position | 6/10 | Yellow | Strong Arabic angle; missing enterprise table stakes |

## Feature-gap matrix
| Feature | Fieldnote | A | B | C |
|---|---|---|---|---|
| AI drafting from past answers | Yes | Yes | Yes | Partial |
| Arabic-first drafting and bilingual export | Partial | No | Not listed | No |
| Compliance matrix extraction | No | Yes | Yes | No |
| Section approvals | No | Yes | Yes | Yes |
| SSO (SAML/OIDC) | No | Business plan | Enterprise plan | Business plan |
| Answer quality or confidence score | No | Yes | Not listed | Yes |
| Usage-based pricing | No | No | Yes | No |

## Findings
| ID | Severity | Finding | Evidence | Recommended fix | Effort |
|---|---|---|---|---|---|
| CMP-01 | High | SSO is table stakes and Fieldnote lacks it | All three list SSO on business or enterprise plans | Ship SAML and OIDC per tenant | L |
| CMP-02 | Medium | Arabic-first drafting is open space | None of the three lists Arabic drafting or right-to-left export | Make it the lead message once WEB-02 is fixed | M |
| CMP-03 | Medium | Quality scores are becoming expected | A and C show a per-section confidence score | Build on the eval work (AI-02) | M |

## Vision component coverage
| Vision component | Competitors with it |
|---|---|
| Arabic-first drafting | none |
| Learning knowledge base | A (won/lost tagging) |
| Compliance matrix extraction | A, B |
| Answer quality score | A, C |
| Reviewer workflow | A, B, C |
| Enterprise SSO | A, B, C |
| Usage-based billing | B |

## Not assessed
- Prices behind "contact sales"

## Sources
- Competitor websites and pricing pages, checked 2026-12-07 (URLs kept in the private working copy)
