# Step 18: the official `resend` package vs. our hand-written client

Package version read: `resend` 2.57.1 (`.venv/Lib/site-packages/resend/`).

| | resend package | mailroom `mailer.py` |
|---|---|---|
| Request building | `request.py`: `POST {resend.api_url}/emails`, headers `Accept`, `Authorization: Bearer {resend.api_key}`, `User-Agent`; JSON body from the params dict | `httpx.Client` with `base_url` and the Bearer header; JSON body `from`, `to`, `subject`, `text` |
| Where the server address comes from | `RESEND_API_URL`, read **once at import** (default `https://api.resend.com`) | `RESEND_API_URL`, read each run (default `http://localhost:4000`) |
| Missing key | sends `Bearer None` | defaults to `re_practice` |
| Error handling | `raise_for_code_and_type` maps status + `name` to exception classes (`ValidationError`, `RateLimitError`, ...). A network failure becomes `ResendError` **code 500**, type `HttpClientError`, so "server not running" looks like a server crash unless you check the type | `Rejected` (4xx), `RateLimited` (429), `ServerTrouble` (5xx, timeout), `ServerDown` (no connection), each with one plain sentence |
| Timeout | 30 s (`RequestsClient(timeout=30)`) | 10 s |
| Retry | **none**; "retry" only appears in idempotency docstrings | ours, below |
| Guards | none: it will send to any address and any server | refuses non-local servers and non-practice recipients |

## Our retry rule (in `mailer.py` and `batch.py`)

- Retry only when trying again can help: no connection, a timeout, 429, or a 5xx.
- At most 3 tries, with waits of 0.5 s then 1.0 s.
- Never retry any other 4xx: the server has said no.
- Every send carries `Idempotency-Key: <issue>/<recipient>` (e.g.
  `issue-01/delivered@resend.dev`), so a retry can never create a second email.

## Live proof on the practice server

```
send-one issues/issue-01.md --to delivered@resend.dev         -> id f342f55c-...
send-one issues/issue-01.md --to delivered@resend.dev         -> id f342f55c-... (same)
send-one issues/issue-01.md --to delivered@resend.dev --sdk   -> id f342f55c-... (same)
emails on the server: +1
same key, subject changed to "The Steep Club opens on Monday"
  -> The server rejected the email (409): The idempotency key was used with a different request
```

`send-one --sdk` sends through the package; our guards still run first,
and `resend.api_url` / `resend.api_key` are set from our settings each time.
