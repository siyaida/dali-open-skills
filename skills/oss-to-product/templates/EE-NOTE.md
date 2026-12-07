# VENDOR-NOTE: code under a separate licence

This folder (`{{OPEN_CORE_DIR}}/`) is covered by **{{OPEN_CORE_LICENCE}}** (see the licence file in
this folder), not by the project's main licence. It stays in the tree because the build imports it.

## How {{PRODUCT_NAME}} deployments keep it from running in production

| Control | Setting | Where |
|---|---|---|
| {{CONTROL_1}} | {{SETTING_1}} | {{FILE_1}} |
| {{CONTROL_2}} | {{SETTING_2}} | {{FILE_2}} |

<!-- Typical controls: the project's self-host flag that bypasses premium checks; no
payment-provider keys in the environment; a build flag that excludes the folder. -->

## How this was verified

- Code path traced: {{CALL_SITES}}  (the entry points that would reach this folder, and the
  condition that blocks each one)
- Runtime check: {{RUNTIME_EVIDENCE}}  (for example: no requests to the payment provider in
  24 h of logs; the billing routes answer 404)
- Verified on upstream commit {{UPSTREAM_SHA}} by {{WHO}} on {{DATE}}

Re-verify after every upstream merge: new features can add new call sites.
