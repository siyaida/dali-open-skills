# LLM analytics mode (PostHog "AI Observability")

Turns on when the backend calls the Anthropic or OpenAI SDKs (or another LLM SDK), or shells out to
an LLM CLI. Verified 2026-12-07 against posthog 8.13 (Python), @posthog/ai 8.24 (Node) and
posthog.com/docs/ai-observability. PostHog renamed the product from "LLM analytics" to "AI
Observability"; event names did not change.

## What gets captured

| Event | Meaning |
|---|---|
| `$ai_generation` | One model call: provider, model, input/output tokens, cost, latency, status, optional content |
| `$ai_trace` | One user-facing action that may contain many calls |
| `$ai_span` | A step inside a trace (retrieval, tool call, post-processing) |
| `$ai_embedding` | An embedding call |
| `$ai_metric`, `$ai_feedback` | Scores and user feedback linked to a trace |

The wrappers produce the first four for you. Capture `$ai_*` by hand only for calls a wrapper cannot
see (CLI subprocesses, unsupported SDKs).

## Decide at the gate

1. **Privacy (G41).** Options:
   - full content (best for prompt debugging),
   - metadata only for everything: `Posthog(..., privacy_mode=True)`,
   - metadata only for some calls: `posthog_privacy_mode=True` on those calls (per-call privacy can
     only turn privacy on, never off),
   - redaction rules in `before_send` (for example drop `$ai_input` for operations on customer files).
   Default this skill proposes for B2B documents: client-level `privacy_mode=True`.
2. **Who is the user** for each call site: the request context (middleware + `identify_context`)
   covers calls made inside a request; workers need an explicit `posthog_distinct_id`.
3. **Trace shape**: one `posthog_trace_id` per user action (for example
   `f"tender-{tender_id}-draft-{uuid4()}"`), shared by every call that action makes.

## Python: Anthropic and OpenAI

```python
from posthog.ai.anthropic import Anthropic          # also AsyncAnthropic, AnthropicBedrock, AnthropicVertex
from posthog.ai.openai import OpenAI                # also AsyncOpenAI, AzureOpenAI, AsyncAzureOpenAI

claude = Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"], posthog_client=ph)
gpt = OpenAI(api_key=os.environ["OPENAI_API_KEY"], posthog_client=ph)

msg = claude.messages.create(
    model=settings.anthropic_model,                  # keep model IDs in config, not code
    max_tokens=2048,
    messages=[{"role": "user", "content": prompt}],
    posthog_distinct_id=str(user.id),                # optional inside a request context
    posthog_groups={"company": str(user.company_id)},
    posthog_trace_id=trace_id,
    posthog_properties={"operation": "draft_answer", "tender_id": tender_id},
    posthog_privacy_mode=True,                       # optional, per call
)
```

The wrapped classes subclass the vendor SDK, so everything else (`messages.stream`, tools, async)
works the same. `posthog_client` may be omitted when the module-level default client is configured;
passing it explicitly is clearer. Full drop-in: `examples/python/llm_clients.py`.

**Model IDs:** never hard-code them in the wrapper. Read them from settings so a model change is a
config change; check the provider's model list when you set the default.

Other Python integrations: `posthog.ai.gemini` (google-genai), `posthog.ai.langchain.CallbackHandler`,
`posthog.ai.openai_agents`, `posthog.ai.claude_agent_sdk`, `posthog.ai.otel` (OpenTelemetry spans).

## Node / edge

```ts
import { PostHog } from 'posthog-node';
import { Anthropic } from '@posthog/ai/anthropic';
import { OpenAI } from '@posthog/ai/openai';

const ph = new PostHog(process.env.POSTHOG_PROJECT_TOKEN!, { host: process.env.POSTHOG_HOST });
const claude = new Anthropic({ apiKey: process.env.ANTHROPIC_API_KEY!, posthog: ph });

await claude.messages.create({
  model: process.env.ANTHROPIC_MODEL!,
  max_tokens: 1024,
  messages: [{ role: 'user', content: prompt }],
  posthogDistinctId: userId,
  posthogTraceId: traceId,
  posthogGroups: { company: tenantId },
  posthogPrivacyMode: true,
});
```

Vercel AI SDK: `withTracing` from `@posthog/ai/vercel` supports provider spec v5/v6 only. For AI SDK
v7, PostHog documents `PostHogSpanProcessor` from `@posthog/ai/otel` with the SDK's telemetry.
LangChain JS: `LangChainCallbackHandler` from `@posthog/ai/langchain`.

## Streams (G42)

The generation event is sent when the stream finishes. Always consume to the end, or close in
`finally`:

```python
with claude.messages.stream(model=..., max_tokens=..., messages=..., posthog_trace_id=trace_id) as stream:
    for text in stream.text_stream:
        yield text
```

## Costs (G43)

Cost comes from PostHog's model price table. For models it does not know, set custom pricing in
project settings, or pass `"$ai_total_cost_usd"` (and input/output costs) in `posthog_properties`.

## Silent-failure trap (G27)

```python
try:
    from posthog.ai.anthropic import Anthropic
except ImportError:                       # only ImportError; anything else must surface
    logger.warning("posthog.ai unavailable; Anthropic calls will not be traced")
    from anthropic import Anthropic
```

A broad `except Exception` here once hid a wrong import path for weeks: the app worked, the AI
dashboard stayed empty.

## CLI subprocess fallback (G44)

When the app runs an LLM CLI (for example `claude -p "<prompt>" --output-format json`), no wrapper
sees the call. Capture `$ai_generation` from the CLI's JSON result. Metadata only:

```python
def capture_cli_generation(result: dict, *, distinct_id: str | None, operation: str,
                           trace_id: str, model: str, prompt_chars: int) -> None:
    usage = result.get("usage") or {}
    props = {
        "$ai_provider": "anthropic",
        "$ai_model": model,
        "$ai_trace_id": trace_id,
        "$ai_latency": (result.get("duration_ms") or 0) / 1000,
        "$ai_total_cost_usd": result.get("total_cost_usd"),
        "$ai_is_error": bool(result.get("is_error")),
        "$ai_http_status": 500 if result.get("is_error") else 200,
        "operation": operation,
    }
    if "input_tokens" in usage:            # use real counts when the CLI reports them
        props["$ai_input_tokens"] = usage["input_tokens"]
        props["$ai_output_tokens"] = usage.get("output_tokens")
    else:                                   # rough estimate; mark it so nobody trusts it blindly
        props["$ai_input_tokens"] = max(1, prompt_chars // 4)
        props["token_count_estimated"] = True
    try:
        ph.capture("$ai_generation", distinct_id=distinct_id, properties=props)
    except Exception as exc:                # never `pass`: a silent failure here went unnoticed for hours
        logger.warning("AI capture failed for %s: %s", operation, exc)
```

Check the CLI's JSON shape on the installed version before relying on field names. Plan the move
to the SDK path: it gives exact tokens, cost and content controls for free.

## User feedback

Capture `$ai_feedback` (or `$ai_metric` for scores) with `$ai_trace_id` set to the trace ID the
backend used, so it attaches to the right trace; return that ID to the browser in the API response.
Check posthog.com/docs/ai-observability for the current feedback property names before wiring the
UI.

## Verify

- One AI action → one `$ai_trace` with N `$ai_generation` events, each with model, tokens, cost,
  the user and the company group.
- With privacy on, `$ai_input` / `$ai_output_choices` are absent.
- A forced provider error produces a generation with an error status and an Error Tracking entry.
