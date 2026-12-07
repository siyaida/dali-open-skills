// src/posthog.ts + app wiring for an Express API (Fieldnote example). Checked against posthog-node 6.7.
import express from 'express';
import { PostHog, setupExpressErrorHandler, setupExpressRequestContext } from 'posthog-node';

const token = process.env.POSTHOG_PROJECT_TOKEN;
const host = process.env.POSTHOG_HOST; // https://eu.i.posthog.com or https://us.i.posthog.com (G08)

export const posthog =
  token && host
    ? new PostHog(token, {
        host,
        secretKey: process.env.POSTHOG_SECRET_KEY, // optional, local flag evaluation, server only (G36)
        enableExceptionAutocapture: true, // opt-in (G11)
        // serverless or edge: flushAt: 1, flushInterval: 0, or await posthog.shutdown() per invocation
      })
    : null;

const app = express();
app.use(express.json());

if (posthog) {
  // Reads X-POSTHOG-DISTINCT-ID / X-POSTHOG-SESSION-ID into a per-request context (G23).
  setupExpressRequestContext(posthog, app);
}

interface AuthedRequest extends express.Request {
  user?: { id: string; companyId?: string };
}

// Your auth middleware sets req.user from a verified token. The tracing headers are hints only (G24).

app.post('/api/tenders/:id/submit', async (req: AuthedRequest, res) => {
  const user = req.user;
  if (!user) return res.status(401).end();
  const groups = user.companyId ? { company: user.companyId } : undefined;

  if (posthog) {
    const flags = await posthog.evaluateFlags(user.id, { groups }); // groups for group-targeted flags (G33)
    const useV2 = flags.isEnabled('tender-autofill-v2');
    // ... business logic using useV2 ...
    posthog.capture({
      distinctId: user.id, // the verified user, not the header
      event: 'tender submitted',
      properties: { tender_id: req.params.id, autofill: useV2 ? 'v2' : 'v1' },
      groups,
      flags, // events carry the exact flag values used (G34)
    });
  }
  res.json({ ok: true });
});

if (posthog) {
  // After all routes: captures errors that reach Express's error handling.
  setupExpressErrorHandler(posthog, app);
}

const server = app.listen(Number(process.env.PORT ?? 8000));

async function shutdown() {
  server.close();
  await posthog?.shutdown(); // flush the queue
  process.exit(0);
}
process.on('SIGTERM', shutdown);
process.on('SIGINT', shutdown);
