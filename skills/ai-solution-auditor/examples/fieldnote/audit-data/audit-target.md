# Audit target: Fieldnote

No passwords, keys or tokens in this file. Credentials are referenced, never written.

- **Product**: Fieldnote, a B2B SaaS that drafts responses to tenders (RFPs) from a tenant's past answers
- **Users**: bid managers and proposal writers at mid-size companies; tenant admins
- **Business model**: per-seat subscription, annual contracts
- **Languages**: English and Arabic
- **Team**: 4 engineers, 1 designer, 1 product lead
- **Pain points (owner)**: Arabic screens feel broken, drafting costs keep rising, enterprise prospects ask for SSO
- **Known competitors**: three tender-response platforms (names in competitor-analysis.md as A, B, C)

## Targets

- Website: https://www.fieldnote.example
- Web app: https://app.fieldnote.example (staging: https://staging.fieldnote.example)
- Back office: https://app.fieldnote.example/admin (test tenant `acme.fieldnote.example`; the user signed in to the browser session)
- Code: local clone at `./fieldnote` (read-only)

## Scope

- website: in scope
- backoffice: in scope
- infra: in scope
- ai: in scope
- competitors: in scope
- regional: not in scope (owner decides after this audit)

## Infra consent

- Status: approved by the user on 2026-12-07
- Host: 203.0.113.10, port 22, user `audit` (key: ssh-agent)
- Server: production, single host (Docker Compose)
- Sections: all default sections
- `--sudo`: approved · `--deep`: not approved
- Window: any time; low load expected

## Live AI probing

- Status: approved on staging only, cap 20 prompts, test tenant only
