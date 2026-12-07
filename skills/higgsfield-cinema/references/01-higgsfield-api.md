# 01 - Higgsfield API: auth, endpoints, lifecycle, billing

Verified 2026-12-07 against docs.higgsfield.ai (quickstart, authentication, requests,
file uploads, rate limits, billing and retention) and the public OpenAPI spec
(`python ${CLAUDE_SKILL_DIR}/scripts/submit.py spec` prints it). Lines marked "observed
2026-04" come from an earlier production run and were not re-tested.

## Base URL and auth

```
Base:   https://api.higgsfield.ai
Header: Authorization: Key <api_key_id>:<api_key_secret>
```

- Keys are created in the Higgsfield console and shown once. `submit.py` reads
  `HF_API_KEY_ID` + `HF_API_KEY_SECRET` (the quickstart's names) or `HF_KEY="id:secret"`
  (the Python SDK's name) from the environment or `./.env`. The Node SDK uses
  `HF_CREDENTIALS` in the same format.
- Observed 2026-04: the older base `https://platform.higgsfield.ai` with the same header.
  Set `HF_API_BASE` if your account still uses it.
- Official SDKs: `pip install higgsfield-client`, `npm install @higgsfield/client`. The
  scripts here use only the Python standard library, so nothing else is needed.

## Endpoints

| Call | Purpose |
|---|---|
| `POST /{model-id}` | submit a generation, e.g. `/higgsfield-ai/soul/standard` |
| `GET /requests/{id}/status` | status, and the result once completed |
| `POST /requests/{id}/cancel` | cancel while still `queued` (refunded) |
| `DELETE /requests/{id}` | delete a finished request's files now (billing records stay) |
| `POST /estimate/{model-id}` | price a request with the same body, before submitting (USD) |
| `POST /files/generate-upload-url` | get a presigned URL to upload a local file |

The submit reply holds `request_id`, `status`, `status_url`, `cancel_url` and
`expires_after`. Use the returned URLs rather than building them. The estimate reply's field
names are not documented; `submit.py` prints it raw and reads the first USD-like number.

## Lifecycle

```
queued -> in_progress -> completed | failed | nsfw | canceled
```

`queued` can be cancelled; `in_progress` cannot. `nsfw` means moderation rejected the input or
output. Results, on the same status URL:

- images: `{"images": [{"url": ...}]}`
- video: `{"video": {"url": ...}}`
- audio: `{"audio": {"url": ...}}` and an `audios` list
- some 3D and video tools add extra artefacts (zip, mov, fbx and similar)

## Idempotency and limits

- Send an `Idempotency-Key` header with every submission. After a timeout or network error,
  resend with the same key and you get the same request, not a second bill. `submit.py`
  derives the key from the job id, model, resolved arguments and an attempt counter.
- Concurrency limits depend on the account and model (see the console). Requests above the
  concurrency limit are accepted and queued. When the account queue is full you get `429`
  with `Retry-After` (code `account_queue_full`), and nothing is created or charged. A `503`
  with `admission_control_unavailable` means retry with backoff.
- Observed 2026-04 on the older platform: a hard `400` at 4 concurrent jobs. The 2026-12 docs
  describe queueing instead; `submit.py` handles both by retrying.
- Higgsfield's API guide (2026-09) says creating a key unlocks 20 concurrent requests. Treat
  the console value as the truth.

## Billing and retention

- Successful generations are charged to a prepaid USD balance (video per second of output,
  images per image, DoP per generation, per Higgsfield's API guide, 2026-09).
- `failed` and `nsfw` requests are not charged, and any reservation is refunded; a cancelled
  queued request is refunded (verified 2026-12). Observed 2026-04: an `nsfw` result appeared
  to be billed. Check your balance after any moderation rejection.
- Output files are kept for 7 days after the request finishes, then deleted. Download at
  once (the scripts do). Shorten retention with the `Hf-Expires-After` header (minimum one
  hour) or delete with `DELETE /requests/{id}`.

## Uploads (reference images, keyframes, audio)

1. `POST /files/generate-upload-url` with `{"content_type": "image/png"}` returns
   `public_url`, `upload_url` (presigned, valid one hour) and `upload_headers`.
2. `PUT` the bytes to `upload_url` with every header from `upload_headers`. Do not send
   your Higgsfield `Authorization` header to the storage URL.
3. Pass `public_url` as the model's input (`image_url`, `video_url`, `audio_url`).

Accepted types: `image/jpeg`, `image/png`, `image/webp`, `image/gif`, `audio/wav`,
`video/mp4`. `submit.py` caches uploads by file hash so re-runs do not upload again.

## Webhooks

Submissions can carry a webhook so Higgsfield calls you when a request finishes (see the
docs' webhooks and webhook-security pages). The scripts poll instead, so no public endpoint is
needed.
