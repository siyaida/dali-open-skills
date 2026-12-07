# Surveys, product tours, logs, workflows and CDP

These are usually roadmap items. Verified against posthog.com/docs (2026-12-07).

## Surveys

- Surveys render in the browser SDK from remote config; they need the proxy and identity working.
- Trigger pattern: create the survey with an event condition, then fire the event in the app.

```ts
posthog.capture('show tender feedback survey');
```

- Event triggers work only for events captured by the browser SDK.
- The survey type in posthog-js carries `conditions.events = { repeatedActivation?, values: [{ name }] }`.
- **G38:** a survey created through the API or the MCP `survey-create` tool may come back without its
  conditions. Read it back; if `conditions` or `start_date` are missing, set them with
  `survey-update`. Creating any survey needs the user's approval.
- Response events (`survey shown`, `survey sent`, `survey dismissed`) arrive in the normal event
  stream with the survey ID.
- `disable_surveys: true` turns them off (for example in end-to-end tests).

## Product tours

Built and targeted in the PostHog app, rendered by the browser SDK from remote config. No app code
beyond init and identity. They share the remote-config path with surveys, so a blocked proxy blocks
both.

## Logs

PostHog Logs is OpenTelemetry-native. Free monthly volume, then usage pricing (check
posthog.com/pricing).

**Browser (posthog-js 1.368+):**

```ts
posthog.init(token, {
  logs: { serviceName: 'fieldnote-web', environment: import.meta.env.MODE, serviceVersion: APP_VERSION },
});
posthog.logger.info('tender exported', { tender_id: id });
posthog.captureLog({ body: 'export failed', level: 'error', attributes: { tender_id: id } });
```

`logs.captureConsoleLogs: true` forwards every `console.*` call; review what libraries print first
(G20). Without `serviceName`, records group under `unknown_service`.

**Node (posthog-node 5.65+):** the `logs` client option and `client.logger`.

**Python:** no PostHog handler (G32). Use OpenTelemetry:

```python
# pip install opentelemetry-sdk opentelemetry-exporter-otlp-proto-http
import logging, os
from opentelemetry._logs import set_logger_provider
from opentelemetry.sdk._logs import LoggerProvider, LoggingHandler
from opentelemetry.sdk._logs.export import BatchLogRecordProcessor
from opentelemetry.exporter.otlp.proto.http._log_exporter import OTLPLogExporter
from opentelemetry.sdk.resources import Resource

provider = LoggerProvider(resource=Resource.create({
    "service.name": "fieldnote-api",
    "deployment.environment": os.getenv("APP_ENV", "dev"),
}))
provider.add_log_record_processor(BatchLogRecordProcessor(OTLPLogExporter(
    endpoint=f"{os.environ['POSTHOG_HOST']}/i/v1/logs",
    headers={"Authorization": f"Bearer {os.environ['POSTHOG_PROJECT_TOKEN']}"},
)))
set_logger_provider(provider)
logging.getLogger().addHandler(LoggingHandler(level=logging.INFO, logger_provider=provider))
```

The OpenTelemetry logs API still lives under underscore modules (`_logs`); pin the OpenTelemetry
versions you test with. `POSTHOG_HOST` here is the ingestion host (`https://eu.i.posthog.com`), not
your proxy.

Wire logs when the app has no central logging, or when logs next to replays and errors would
shorten debugging. Skip when mature logging with alerting exists or compliance needs another store.

## Workflows

Trigger → conditions → actions (Slack, webhook, email, functions), built in the PostHog app. The
integration's job is to capture clean trigger events with stable properties and to list them in the
cookbook. Suggested starters for a B2B SaaS:

| Trigger | Action | Purpose |
|---|---|---|
| `tenant signed up` | Slack message | sales follow-up |
| `subscription cancelled` | webhook to CRM | save flow |
| `$ai_generation` with high cost | Slack to the AI team | cost watch |
| error spike (insight alert) | Slack to on-call | early warning |

## CDP destinations and the data warehouse

Destinations forward events (warehouses, CRMs, other analytics). Keep properties flat and names
stable; nested objects flatten differently per destination. Destinations and high-volume workflows
add processing on top of ingestion; flag cost at the gate. The data warehouse imports billing or CRM
tables for joins in SQL; syncs are asynchronous.
