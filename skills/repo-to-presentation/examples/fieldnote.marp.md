---
marp: true
theme: default
paginate: true
size: 16:9
footer: "Fieldnote engine · onboarding"
style: |
  section { font-family: Arial, sans-serif; color: #0F2A44; background: #FFFFFF; }
  h1, h2 { color: #0F2A44; }
  h2::before { content: ""; display: block; width: 48px; height: 6px; background: #3DD6B5; margin-bottom: 14px; }
  section.lead { background: #0F2A44; color: #FFFFFF; }
  section.lead h1 { color: #FFFFFF; }
  section.rtl { direction: rtl; text-align: right; letter-spacing: 0; }
  code { font-family: Consolas, monospace; }
  table { font-size: 22px; }
---

<!-- _class: lead -->
<!-- _paginate: false -->

# Fieldnote engine

Answer every tender like your best one.

Onboarding · Platform team · 2026-12-07

<!-- Source: README title and tagline. Fieldnote is a fictional example. -->

---

## Why this exists

- Bid teams answer the same 300 questions in every tender (RFP)
- Past answers live in old documents nobody can search
- Fieldnote drafts each answer from the best past ones, with sources
  - A human approves every answer before it leaves

<!-- Source: README intro and the product brief in docs/. -->

---

## How a tender flows through the system

```mermaid
flowchart LR
  Upload --> Parse --> Retrieve --> Draft --> Review
```

`apps/web` → `services/parser` → `services/retrieval` → `services/drafting` → `apps/web`

<!-- Marp does not render Mermaid by itself: pre-render with mermaid-cli to SVG and use ![](flow.svg). -->

---

## Tech stack

| Layer | Detail |
|---|---|
| Web app | TypeScript, Next.js |
| Services | Python 3.12, FastAPI |
| Search | PostgreSQL with pgvector |
| Tests | 412 test files (pytest, Playwright) |
| CI | lint, unit, e2e, deploy-staging |

---

## Run it locally

```bash
git clone https://git.fieldnote.example/platform/fieldnote
cd fieldnote
cp .env.example .env        # fill LLM_API_KEY
docker compose up -d db
make dev                    # web on :3000, services on :8000
make test
```

---

## By the numbers

| 4,812 | 23 | 412 | v3.4.0 |
|:---:|:---:|:---:|:---:|
| commits | contributors | test files | latest tag |

<!-- Source: git history as of 2026-12-07. These are not customer metrics. -->

---

<!-- _class: rtl -->

## لماذا نبني Fieldnote

- فرق العطاءات تجيب على الأسئلة نفسها في كل مناقصة
- يقترح Fieldnote إجابة من أفضل الإجابات السابقة مع ذكر المصادر
- لا تخرج أي إجابة قبل موافقة شخص من الفريق

---

<!-- _class: lead -->
<!-- _paginate: false -->

# Welcome aboard

Questions: the platform team · docs/ONBOARDING.md

app.fieldnote.example
