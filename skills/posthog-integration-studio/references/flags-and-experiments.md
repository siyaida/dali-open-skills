# Feature flags and experiments

Verified against posthog 8.13 (Python), posthog-node 6.7, posthog-js 1.457 and
posthog.com/docs/feature-flags (2026-12-07).

## Server side: evaluate once per request

```python
flags = ph.evaluate_flags(
    str(user.id),
    groups={"company": str(user.company_id)},       # required for group-targeted flags (G33)
)
if flags.is_enabled("tender-autofill-v2"):
    result = autofill_v2(tender)
else:
    result = autofill_v1(tender)

ph.capture("tender autofilled", distinct_id=str(user.id),
           groups={"company": str(user.company_id)},
           flags=flags)                              # events carry the exact values used (G34)
```

`evaluate_flags` makes one `/flags` request (or none, with local evaluation) and returns a snapshot
with `is_enabled(key)` and `get_flag(key)`. Pass `flag_keys=[...]` to limit what it evaluates.
Single-flag helpers (`feature_enabled`, `get_feature_flag`, `get_feature_flag_payload`) still work;
pass `groups=` to every one. A helper that always adds the tenant keeps call sites from forgetting
(`examples/python/flags.py`).

Node: `client.evaluateFlags(distinctId, { groups })` and `capture({ ..., flags })` follow the same
pattern; `isFeatureEnabled` / `getFeatureFlag` also accept `groups`.

## Local evaluation (G36)

```python
Posthog(token, host=..., secret_key=os.environ["POSTHOG_SECRET_KEY"], poll_interval=30)
```

```ts
new PostHog(token, { host, secretKey: process.env.POSTHOG_SECRET_KEY, featureFlagsPollingInterval: 30000 })
```

PostHog recommends a project secret API key (`phs_`) with `feature_flag:read`; a personal API key
also works. `personal_api_key` / `personalApiKey` are deprecated aliases. Server only.
Cohort and some property conditions can still fall back to remote evaluation; pass
`only_evaluate_locally=True` when a network call is unacceptable and handle the missing flags.

## Browser

```ts
posthog.onFeatureFlags(() => {
  if (posthog.isFeatureEnabled('tender-autofill-v2')) showNewAutofill();
});
const variant = posthog.getFeatureFlag('onboarding-checklist'); // string | boolean | undefined
```

posthog-js includes the groups set by `posthog.group()`. To avoid flicker on first paint, bootstrap
flags evaluated on the server:

```ts
posthog.init(token, { bootstrap: { distinctID: userId, isIdentifiedID: true, featureFlags: serverFlags } });
```

- `flags_api_host` sends `/flags` through a separate proxy (kill switches that must survive
  analytics blocking).
- `evaluation_contexts: ['web']` limits which flags the browser evaluates (old name
  `evaluation_environments` is deprecated, G37).

## Experiments

An experiment is a multivariate flag plus a goal metric.

```python
variant = flags.get_flag("pricing-page-test")
if variant in (None, "control"):     # None while the experiment is a draft (G35)
    return render_control()
return render_variant(variant)
```

- Expose the variant through the same snapshot you attach to the conversion event.
- Do not branch on a flag in the browser and count the conversion on the server with a different
  evaluation; use one source.

## Kill switches

- **Release flags** (`tender-autofill-v2`): treat `False` **or** missing as off, so a PostHog outage
  never turns an unfinished feature on.
- **Kill switches** (`kill-ai-drafting`): flag on means feature off. A missing flag leaves the feature
  running, which is right for stable features. For anything where running unchecked is the risk,
  use a release flag instead.
