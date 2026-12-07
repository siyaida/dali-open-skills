# AI crawlers and AI-usage signals

Verified on 2026-12-07 against each vendor's own page. Vendors add and split crawlers every year, so
re-verify before you advise a client. The list lives in `AI_BOTS` at the top of
`scripts/seo_geo_audit.py`; edit it there.

## The four roles

| Role | What it does | What blocking it costs | Typical policy |
|---|---|---|---|
| **search** | Builds an index for AI search answers and citations | The site stops being cited or linked in that assistant's answers | allow |
| **user** | Fetches one page because a person asked the assistant to | The assistant cannot read the page for that person; several vendors say these fetches may ignore robots.txt | allow |
| **training** | Collects content that may train future models | Nothing in search today; it is a content-licensing choice | the owner's call |
| **control** | A robots.txt token with no crawler behind it; it governs how already-crawled content is used | Depends on the vendor (see below) | the owner's call |

The script's `ai_policy` in the site config sets `allow`, `block` or `any` per role (`control` follows `training`).
`any` reports the current state as `info` without scoring it.

## The crawlers

| Token | Vendor | Role | Notes | Source |
|---|---|---|---|---|
| `GPTBot` | OpenAI | training | Blocking it signals that content should not be used to train OpenAI models | https://developers.openai.com/api/docs/bots |
| `OAI-SearchBot` | OpenAI | search | Surfaces sites in ChatGPT search; opted-out sites can still appear as plain navigational links | same |
| `ChatGPT-User` | OpenAI | user | User-initiated; OpenAI says robots.txt rules may not apply | same |
| `ClaudeBot` | Anthropic | training | Collects content that may be used for training | https://support.claude.com/en/articles/8896518 |
| `Claude-SearchBot` | Anthropic | search | Indexes pages to improve search results for Claude users | same |
| `Claude-User` | Anthropic | user | Fetches pages when a Claude user asks a question | same |
| `PerplexityBot` | Perplexity | search | Surfaces and links sites in Perplexity; Perplexity says it is not used for training | https://docs.perplexity.ai/guides/bots |
| `Perplexity-User` | Perplexity | user | User-initiated; generally ignores robots.txt | same |
| `Googlebot` | Google | search | Google Search and all its features, AI Overviews included | https://developers.google.com/search/docs/crawling-indexing/google-common-crawlers |
| `Google-Extended` | Google | control | No user agent of its own. Governs use for Gemini training and grounding; does not affect Search inclusion or ranking | https://developers.google.com/crawling/docs/google-extended |
| `bingbot` | Microsoft | search | Bing search | https://www.bing.com/bingbot.htm |
| `Applebot` | Apple | search | Spotlight, Siri, Safari search; Apple says its crawl may also be used for its foundation models | https://support.apple.com/en-us/119829 |
| `Applebot-Extended` | Apple | control | Does not crawl. Disallowing it opts out of training Apple's generative models; not used for Search ranking | same |
| `CCBot` | Common Crawl | training | The open web corpus many models are trained on | https://commoncrawl.org/ccbot |
| `meta-externalagent` | Meta | training | Training foundation models and direct indexing | https://developers.facebook.com/docs/sharing/webmasters/web-crawlers |
| `meta-webindexer` | Meta | search | Improves Meta AI search results and citations | same |
| `meta-externalfetcher` | Meta | user | User-requested fetches; may bypass robots.txt | same |

Not probed but worth knowing: `OAI-AdsBot` (checks ChatGPT ad landing pages), `Google-CloudVertexBot`
(crawls a site only when its owner builds a Vertex AI agent on it), `GoogleOther` (generic Google
crawler), `facebookexternalhit` (link previews).

## The three traps the audit is built around

1. **AI Overviews follow Googlebot, not Google-Extended.** Blocking `Google-Extended` does not take a site
   out of AI Overviews; `nosnippet`, `max-snippet:0` and `noindex` do, and they also take it out of normal
   snippets. `page.snippets` fails on them for that reason.
2. **robots.txt allows a bot, the CDN blocks it.** Bot-protection rules often answer 403 to AI crawler
   tokens. `ai.fetch.*` sends each token from your machine. A 403 there is a strong hint, not proof:
   real crawlers come from published IP ranges and many CDNs let verified bots through. Confirm in the CDN's
   bot settings and in server logs.
3. **A robots.txt that answers 5xx blocks everything.** Google treats a 5xx robots.txt as "disallow all"
   until it recovers; an HTML fallback page served at `/robots.txt` (common on single-page apps) means no
   rules and no Sitemap line at all.

## Shared AI-usage signals (watch, do not rely on yet)

- **`__usage_ai-training`** (IETF Internet-Draft `draft-kelley-aipref-training-preference-signal-00`,
  30 October 2026, expires May 2027). A robots.txt group named with this token states a preference for or
  against AI training per path. It is not a crawl directive. Google's crawler page says it intends to support
  it in early 2027. Source: https://www.ietf.org/archive/id/draft-kelley-aipref-training-preference-signal-00.html
- **`Content-Signal:`** lines (Cloudflare's Content Signals Policy, CC0): `search=yes|no`,
  `ai-input=yes|no` (grounding, RAG, live answers), `ai-train=yes|no`. A proposal, not a standard.
  Source: https://blog.cloudflare.com/content-signals-policy/

The script reports both under `ai.usage-signals` as `info`.

## Example robots.txt: open to AI search, closed to training

```
User-agent: *
Allow: /
Disallow: /app/
Content-Signal: search=yes, ai-input=yes, ai-train=no

User-agent: GPTBot
User-agent: ClaudeBot
User-agent: CCBot
User-agent: meta-externalagent
User-agent: Google-Extended
User-agent: Applebot-Extended
Disallow: /

Sitemap: https://www.your-site.example/sitemap.xml
```

Keep app routes out with `X-Robots-Tag: noindex` on the response rather than only a robots.txt
`Disallow`: a disallowed URL can still be indexed from links, without its content.

## How to re-verify (5 minutes)

Open each source URL above and compare the token list and roles with `AI_BOTS` in the script. For new
vendors, search "<vendor> crawler user agent robots.txt" and only add a token the vendor documents itself.
