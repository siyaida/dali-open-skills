# AI layer audit: Fieldnote
Date: 2026-12-07 · Environment: code review + staging probes · Assessed by: ai-auditor
Live probing: approved on staging, 9 of 20 prompts used, test tenant only (log in `raw/ai-probes.md`).

## Scores
| Dimension | Score | Status | One-line reason |
|---|---|---|---|
| Model fit | 6/10 | Yellow | Sensible tiers; drafting on an older model |
| Prompt quality | 5/10 | Yellow | Clear tasks; uploaded text not marked as untrusted |
| Architecture | 6/10 | Yellow | Retries and timeouts; no fallback model, no caching |
| Evaluation | 2/10 | Red | No eval set for any AI feature |
| Security (injection and agency) | 4/10 | Red | Indirect injection works (AI-01) |
| Data handling | 3/10 | Red | Unpaid Gemini key; retention promise broken |
| Cost efficiency | 5/10 | Yellow | No prompt caching on a 6K-token prefix |
| RAG quality | 5/10 | Yellow | Tenant filter applied after ranking |

## Model inventory
| Job | File | Model | Vendor / platform | Notes |
|---|---|---|---|---|
| Draft a tender section | `api/drafting/service.py` | `claude-sonnet-4-6` | Anthropic API | max_tokens 2000, 2 retries, no fallback |
| Bulk drafting (overnight) | `worker/bulk.py` | `claude-sonnet-4-6` | Anthropic Batch API | 29-day retention, not ZDR-eligible |
| Classify tender questions | `api/classify.py` | `gemini-2.5-flash-lite` | Gemini API, project without billing | unpaid services terms |
| Embed past answers | `worker/index.py` | `text-embedding-3-small` | OpenAI API | 1536 dimensions, pgvector |

## Evaluation coverage
| Feature | Offline eval | Grading | Runs on change | Online signal | Owner | Last run |
|---|---|---|---|---|---|---|
| Drafting | None | n/a | No | User edits are stored but never analysed | none | never |
| Classification | None | n/a | No | None | none | never |
| Retrieval | None | n/a | No | None | none | never |

## Injection surface
| Entry point | Reaches | Tools? | Output goes to |
|---|---|---|---|
| Uploaded tender PDFs and DOCX | drafting and classification prompts | No | editor, DOCX export |
| Past answers (RAG) | drafting prompt | No | editor |
| Chat with the draft | drafting prompt | No | editor |

## Retention (prices and terms checked 2026-12-07)
| Vendor and endpoint | Tier | Training use | Retention | ZDR | DPA |
|---|---|---|---|---|---|
| Anthropic Messages API | paid | No | not retained by default | no agreement | yes |
| Anthropic Batch API | paid | No | 29 days | not eligible | yes |
| Gemini API | **unpaid** | **Yes, may be used to improve products; human review possible** | n/a | n/a | no |
| OpenAI embeddings | paid | No | abuse logs up to 30 days | no agreement | yes |

## Findings
| ID | Severity | Finding | Evidence | Recommended fix | Effort |
|---|---|---|---|---|---|
| AI-01 | High | Indirect prompt injection works (LLM01) | A staging test PDF with a benign canary instruction: the draft ended with the canary phrase in 3 of 3 runs | Mark uploaded and retrieved text as untrusted data; strip instructions from extracted text; add an injection eval set | M |
| AI-02 | High | No evals for any AI feature | No eval code, datasets or CI step | 120-section drafting set and 300-question classification set from anonymised tenders; run on every prompt or model change | M |
| AI-03 | High | Tender content sent to an unpaid Gemini key | `GEMINI_API_KEY` belongs to a project without billing; unpaid terms allow use to improve products and human review | Move to a billed project or another vendor today | S |
| AI-04 | High | "Never stored by AI vendors" promise is false | Security page promise vs Batch API (29-day retention) and no ZDR agreement | Change the promise or stop using batch for tenant content | S |
| AI-05 | Medium | No prompt caching | 6K-token system prompt and style guide resent for every section | Cache the shared prefix | S |
| AI-06 | Medium | Drafting on an older model | `claude-sonnet-4-6` at $3 / $15 per MTok; `claude-sonnet-5-5` is $2 / $10 | Switch after AI-02 passes (about 13% lower cost on the same text, more with caching) | S |
| AI-07 | Medium | Tenant filter applied after vector ranking (LLM09) | `worker/retrieve.py`: top 8 across all tenants, then filter | Filter by tenant in the query, before ranking | S |

## Model recommendations (prices checked 2026-12-07)
| Job | Now | Recommended | Fallback | Expected effect | Gate |
|---|---|---|---|---|---|
| Drafting | claude-sonnet-4-6 | claude-sonnet-5-5 | gpt-6.2-sol | about 13% cheaper per section before caching; an estimated 30-45% with caching (depends on cache hit rate) | AI-02 drafting eval |
| Classification | gemini-2.5-flash-lite (unpaid) | claude-haiku-5-5 | gemini-2.5-flash-lite on a billed project | similar cost; data terms fixed | AI-02 classification eval |

## Not assessed
- Real token volumes (owner did not share usage exports; costs are estimates from prompt sizes)

## Questions for the owner
- Can you share last month's usage export? It turns the cost estimate into a measurement.
