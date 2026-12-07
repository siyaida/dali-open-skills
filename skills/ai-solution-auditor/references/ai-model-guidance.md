# AI model guidance

Verified on **2026-12-07** against each vendor's own pricing and data pages. Prices and model line-ups
change every few months. **Before quoting a price or calling a model current, open the live page and
write the date you checked.** If you cannot, write "price as of 2026-12-07, not re-checked".

| Vendor | Pricing | Data use and retention |
|---|---|---|
| Anthropic | https://platform.claude.com/docs/en/about-claude/pricing | https://platform.claude.com/docs/en/manage-claude/api-and-data-retention |
| OpenAI | https://developers.openai.com/api/docs/pricing | https://developers.openai.com/api/docs/guides/your-data |
| Google (Gemini API) | https://aistudio.google.com/docs/pricing | https://aistudio.google.com/docs/terms |

Claude models: https://platform.claude.com/docs/en/models/overview, deprecations
https://platform.claude.com/docs/en/about-claude/model-deprecations.
On Amazon Bedrock, Google Cloud (Google managed) or Azure, the cloud's own price list and terms apply.

## How to recommend a model

1. Name the **job** (draft a tender section, classify an email, extract fields, embed a document), its
   volume, its latency need and its quality bar.
2. Pick the **cheapest tier that passes the job's eval**. Tiers below follow each vendor's own positioning
   and price; they say nothing about quality on *this* product's task. Only an eval does.
3. Give a recommended model **and a fallback** from another tier or vendor, for outages and rate limits.
4. Never recommend a switch without the eval that must pass first (see `ai-audit-checklist.md`, evaluation).

## Job to tier (examples, prices per million tokens, input / output, standard tier)

| Job | Tier | Anthropic | OpenAI | Google |
|---|---|---|---|---|
| Hardest reasoning, long agentic work, high-stakes writing | Frontier | Claude Fable 5.2 `claude-fable-5-2` $8 / $40; Claude Opus 5.5 `claude-opus-5-5` $4 / $20 | `gpt-6.2-astra` $8 / $40 | `gemini-4-carbon` $4 / $20 |
| Main product workload: drafting, chat, tool use, RAG answers | Balanced | Claude Sonnet 5.5 `claude-sonnet-5-5` $2 / $10 | `gpt-6.2-sol` $2 / $10; `gpt-6.1-terra` $1 / $5 | `gemini-4-neon` $3 / $15; `gemini-4-hydrogen` $1.50 / $7.50; `gemini-3.8-flash` (see price change below) |
| High volume: classify, route, extract, short summaries | Small | Claude Haiku 5.5 `claude-haiku-5-5` $0.10 / $0.50 (prompts up to 100K tokens) | `gpt-6-luna` $0.10 / $0.50 | `gemini-3.5-flash-lite` $0.30 / $2.50; `gemini-2.5-flash-lite` $0.10 / $0.40 |
| Embeddings (per million input tokens) | n/a | Anthropic has no embedding model; use another vendor | `text-embedding-3-small` $0.02; `text-embedding-3-large` $0.13 | `gemini-embedding-2` $0.20 (text) |

Anthropic's own advice: start with Opus 5.5 for most workloads; Fable 5.2 for demanding reasoning and
long-horizon agentic work; Haiku 5.5 for classification, extraction and routing. OpenAI's "flagship" label
covers both `astra` and `sol`. Google tiers are placed by price (Google calls `gemini-4-carbon` its most
capable reasoning model).

### Discounts

- **Batch**: about 50% off at all three vendors (Google states "Batch API (50% cost reduction)"; OpenAI's batch
  table is about half of standard; Anthropic's batch pricing is 50% of standard). Good for anything nobody waits
  for: nightly re-indexing, bulk drafting, evaluations. Check the retention trade-off below first.
- **Prompt caching**: a cache hit costs a fraction of the input price. Anthropic: 0.05x on Opus 5.5 and
  Sonnet 5.5, 0.025x on Fable 5.2 and 5.1, 0.1x on other models (cache writes cost more than base input).
  OpenAI lists a cached-input price per model (for example `gpt-6.2-sol` $0.10). Google: Gemini 4 models cache
  implicitly only; explicit caching is not supported for them, and caching has a storage price per hour.

## Gotchas that change the numbers (all as of 2026-12-07)

- **Tokenizers differ.** Claude 4.7 and later models use a tokenizer that produces about 30% more tokens for
  the same text (Anthropic's figure; the exact increase depends on content). Moving from Sonnet 4.6
  ($3 / $15) to Sonnet 5.5 ($2 / $10) cuts the list price by a third, but the bill by roughly 13% on the same
  text, before caching. Compare **cost per job on real samples**, never price per token.
- **Scheduled price change.** `gemini-3.8-flash` costs $0.75 / $3.75 through 2026-12-31 and $1.50 / $7.50
  from 2027-01-01. Budget on the 2027 price.
- **Silent re-routing.** `gemini-4-argon` is deprecated; from 2026-12-15 its requests route to
  `gemini-4-carbon` and are billed at Carbon rates. Look for deprecated model IDs in code.
- **Long-prompt price tiers.** Claude Haiku 5.5 costs $0.50 / $2.50 for prompts over 100,000 tokens (five
  times the short-prompt price). OpenAI's listed prices are for inputs up to 272K tokens; Gemini Pro-class
  prices step up above 200K tokens.
- **Retired models.** Several older Claude models (for example Sonnet 4.5, Sonnet 4, Opus 4.1, Opus 4) are
  retired on the Claude API and live on only on some cloud platforms. Code pinned to them needs a migration.
- **Covered Models need retention.** Claude Fable 5.x requires 30-day data retention: an organisation on
  zero data retention gets a 400 error on every request. See below.

## Data use and retention by vendor

Use this to fill the retention table in `ai-audit.md`, then compare it with what the product promises
its own customers.

| | Anthropic (Claude API) | OpenAI (API) | Google (Gemini API) |
|---|---|---|---|
| Used for training by default | No: "never used for model training without your express permission" | No, unless you opt in | **Unpaid services: yes**, content is used to improve products and human reviewers may read it. Paid services (Cloud project with active billing): no |
| Default retention | Prompts and outputs not retained by default, except Covered Models (Fable 5.x), which need 30-day retention. Flagged content may be kept up to 2 years | Abuse-monitoring logs up to 30 days | Paid: logged "for a limited period of time" to detect policy violations |
| Zero data retention | Legacy ZDR by agreement with Anthropic sales, per organisation | Modified Abuse Monitoring or ZDR, with prior approval | Not described on the Gemini API terms page; ask Google, or compare Vertex AI's data governance docs |
| Not covered by ZDR | Batch API (29-day retention), Files API, code execution, MCP connector, Agent Skills, Managed Agents (except self-hosted), message threads, Console use | `/v1/batches`, `/v1/files`, `/v1/vector_stores`, `/v1/assistants`, `/v1/threads`, `/v1/conversations`, `/v1/fine_tuning/jobs`, `/v1/evals`, `/v1/agents` and others listed on the page | n/a |
| Region control | `inference_geo` on the Messages API (data residency) | Check the vendor's data residency docs | Check the vendor's docs |

Two findings come up again and again:

1. **A production app on an unpaid Gemini key** sends customer content into product improvement and human
   review. Check which key and project the code uses, not just the model name. (In the EEA, Switzerland and the UK
   the paid terms apply to unpaid use as well.)
2. **"Zero retention" promised to customers while batch, files or stored conversations are used.** Those
   endpoints keep data at every vendor above. Either change the promise or the architecture.

## Self-hosting and open-weight models

Consider it when data must stay on infrastructure the owner controls, volume is high and steady, latency must
be very low, or the model must be fine-tuned on private data. Otherwise an API is cheaper once GPU idle time,
on-call and upgrades are counted.

- Families to evaluate include Llama (Meta), Mistral, Qwen, DeepSeek, Gemma (Google) and gpt-oss (OpenAI).
  Check the current version, the **licence** (several are not open source in the OSI sense and restrict use or
  scale) and the vendor's acceptable-use policy.
- Memory rule of thumb: weights take parameters × bytes per parameter (2 for 16-bit, 1 for 8-bit, about 0.5
  for 4-bit), plus room for the KV cache, which grows with context length and concurrent users. A 70B model
  at 4-bit needs about 35 GB for weights alone.
- Serving stacks seen on servers: vLLM, Text Generation Inference, Ollama, llama.cpp, Triton. An Ollama or
  vLLM port open to the internet is a Critical finding (no authentication by default).

## Cost model (show this in the AI audit)

```
monthly cost = Σ over jobs ( calls per month × ( input tokens × input price
                                                + cached tokens × cache price
                                                + output tokens × output price ) / 1,000,000 )
```

Take token counts from logs or the vendor's usage dashboard when the owner shares them; otherwise estimate from
prompt files and say so. Always show current, recommended and the eval-gated switch side by side.

## Recommendation format

```markdown
### AI-R1 Move tender drafting from Claude Sonnet 4.6 to Claude Sonnet 5.5
- Job: draft one tender section from retrieved past answers (about 9K input, 1.2K output tokens)
- Now: claude-sonnet-4-6, $3 / $15 per MTok · Recommended: claude-sonnet-5-5, $2 / $10 · Fallback: gpt-6.2-sol, $2 / $10
- Prices checked: 2026-12-07 (vendor pricing pages)
- Expected effect: about 13% lower cost per section on the same text (new tokenizer, +30% tokens), more with caching
- Gate: the 120-section eval set passes at or above today's score (AI-04 creates it)
- Effort: S once the eval exists
```
