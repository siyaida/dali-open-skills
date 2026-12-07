# Back office audit: Fieldnote
Date: 2026-12-07 · Environment: production, test tenant only · Assessed by: backoffice-auditor
Access: the user's signed-in browser session. Read-only: nothing was saved, sent or deleted.

## Scores
| Dimension | Score | Status | One-line reason |
|---|---|---|---|
| Feature completeness | 5/10 | Yellow | Core CRUD present; no approvals, no usage reports |
| Usability | 7/10 | Green | Consistent tables, search and filters |
| Access control | 4/10 | Red | Two roles only; no audit log |
| Analytics | 4/10 | Red | Seat counts only; no AI usage or cost per tenant |
| Automation | 5/10 | Yellow | Reminder emails exist; no scheduled exports |

## Findings
| ID | Severity | Finding | Evidence | Recommended fix | Effort |
|---|---|---|---|---|---|
| BO-01 | High | No audit log of admin actions or AI approvals | No log screen; no `audit_log` table in the schema | Append-only audit log with export | M |
| BO-02 | Medium | Only "admin" and "member" roles | Roles screen | Add reviewer and read-only roles | M |
| BO-03 | Medium | No AI usage or cost per tenant | Reports screen shows seats only | Per-tenant tokens, pages and cost report | M |
| BO-04 | Low | No bulk user import | Users screen | CSV import with a dry-run preview | S |

## Not assessed
- Approval and export flows end to end (would require saving data)

## Questions for the owner
- Must tenant admins see other users' drafts, or only their status?
