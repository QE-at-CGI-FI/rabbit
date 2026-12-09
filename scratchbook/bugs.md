---
sut_path: https://api-production-d3790.up.railway.app
commit: unknown (deployed build, observed black-box; no source consulted)
updated: 2026-12-09
external_references: []
---

# Bugs: Rabbit (black-box run, 2026-12-08)

All bugs were reproduced against the deployed system. In the commands, `$B` is `https://api-production-d3790.up.railway.app`, and `-H "X-API-Key: aaa"` is the key used.

There is no specification, so **Expected** is an assumption based on what the system itself signals: OpenAPI types, error messages and UI attributes. Where intent is unclear, the bug says so and links the open question.

Severity is the analyst's judgment, from the user's point of view:

- **High:** a wrong answer or a security exposure.
- **Medium:** a misleading or inconsistent contract.
- **Low:** a surprise with limited impact.

| ID | Title | Severity | Channel | Evidence |
| --- | --- | --- | --- | --- |
| B1 | Results are wrong for every n ≥ 71 | High | API, UI | [result-is-exact-fib-n-plus-1](properties/result-is-exact-fib-n-plus-1.md) |
| B2 | Sequence is shifted by one: returns F(n+1) | Medium, if unintended | API, UI | [result-is-exact-fib-n-plus-1](properties/result-is-exact-fib-n-plus-1.md) |
| B3 | Results break the Fibonacci recurrence | High (same root cause as B1) | API | [result-satisfies-recurrence](properties/result-satisfies-recurrence.md) |
| B4 | UI shows different numbers than the API | High | UI | [ui-shows-api-result-exactly](properties/ui-shows-api-result-exactly.md) |
| B5 | API key is published in the UI page source | High | UI | [api-key-not-published-to-clients](properties/api-key-not-published-to-clients.md) |
| B6 | Trailing-slash redirect downgrades HTTPS to HTTP | High | API, UI | [redirects-stay-on-https](properties/redirects-stay-on-https.md) |
| B7 | Non-canonical numbers are silently reinterpreted | Medium | API | [only-canonical-integers-accepted](properties/only-canonical-integers-accepted.md) |
| B8 | Error bodies don't match the published schema | Medium | API | [error-bodies-match-published-schema](properties/error-bodies-match-published-schema.md) |
| B9 | With duplicate key headers, the first wins | Low | API | [ambiguous-key-headers-rejected](properties/ambiguous-key-headers-rejected.md) |
| B10 | UI silently truncates the typed input | Medium | UI | [ui-input-domain-matches-api](properties/ui-input-domain-matches-api.md) |
| B11 | Error responses reveal the internal rabbit service | Medium | API, UI | Error text seen in the UI on 2026-12-09 |
| B12 | First request after idle fails while rabbit wakes up | Medium | API, UI, Hosting | Railway logs for the rabbit service |

---

## B1: Results are wrong for every n ≥ 71

**Severity:** High. A wrong answer with a 200 status, in 1403 of the 1473 accepted inputs (95% of the range).

**Steps**

```sh
curl -s -H "X-API-Key: aaa" $B/rabbit/70    # {"input":70,"result":308061521170129}
curl -s -H "X-API-Key: aaa" $B/rabbit/71    # {"input":71,"result":498454011879265}
```

**Expected:** `498454011879264`, which is F(72) computed with exact integers.
**Actual:** `498454011879265`. Off by 1 in the last digit.

**Scope**

| n | Correct leading digits | Relative error |
| --- | --- | --- |
| 71 | 14 of 15 | 2.0e-15 |
| 100 | 14 of 21 | 3.4e-15 |
| 500 | 13 of 105 | n/a |
| 1000 | 13 of 209 | n/a |
| 1473 | 12 of 308 | 4.9e-14 |

**Likely cause:** the script shown in the UI computes Binet's formula, `(1/√5)·(φ^(n+1) − ψ^(n+1))`, with floating-point numbers. A double holds about 16 significant digits, which runs out at around F(72) ≈ 5×10¹⁴.

**Note:** the precision loss isn't visible anywhere in the response.

## B2: Sequence is shifted by one, returning F(n+1)

**Severity:** Medium, if unintended. Every result is off by one position.

**Steps**

```sh
for n in 1 2 3 4 5; do curl -s -H "X-API-Key: aaa" $B/rabbit/$n; echo; done
# results 1, 2, 3, 5, 8
```

**Expected (if the rabbit returns the nth Fibonacci number):** 1, 1, 2, 3, 5.
**Actual:** 1, 2, 3, 5, 8, i.e. F(n+1).

**Open question:** nothing published says which is intended. This may be by design. See [result-is-exact-fib-n-plus-1](properties/result-is-exact-fib-n-plus-1.md).

## B3: Results break the Fibonacci recurrence

**Severity:** High. Same root cause as B1, but this check doesn't depend on which offset (B2) is intended.

**Steps**

```sh
curl -s -H "X-API-Key: aaa" $B/rabbit/69   # 190392490709135
curl -s -H "X-API-Key: aaa" $B/rabbit/70   # 308061521170129
curl -s -H "X-API-Key: aaa" $B/rabbit/71   # 498454011879265
```

**Expected:** r(71) = r(70) + r(69) = `498454011879264`.
**Actual:** `498454011879265`.

**Scope:** fails for 1043 of the 1471 values from n = 3 to n = 1473. The first are 71, 72 and 76 to 81.

## B4: The UI shows different numbers than the API

**Severity:** High. The two channels give different answers to the same question.

**Steps**
1. Open `$B/rabbit-ui`, enter `100` and press **Ask the rabbit**.
2. Compare with `curl -s -H "X-API-Key: aaa" $B/rabbit/100`.

**Expected:** the UI shows the same digits as the API.

**Actual**

| n | API | UI |
| --- | --- | --- |
| 80 | `37889062373144008` | `37889062373144010` |
| 100 | `573147844013819035648` | `573147844013819040000` |
| 102 | `1500520536206901248000` | `1.5005205362069012e+21` |
| 1473 | 308 digits | `4.992254605478015e+307` |

**Scope:** 1393 of 1473 values differ, starting at n = 80.

**Cause:** the UI parses the response with `res.json()`, which turns every number into a JavaScript double. Integers above 2⁵³ lose precision, and from 10²¹ JavaScript prints them in exponent notation.

**Note:** fixing B1 does not fix this; the UI needs to handle large integers itself.

**How verified:** by replaying the UI's own script logic in Node.js, then confirmed in Playwright's Chromium, WebKit and Firefox, which all show the same digits as the table.

## B5: The API key is published in the UI page source

**Severity:** High, if the key is meant to protect anything.

**Steps**

```sh
curl -s $B/rabbit-ui | grep -n "X-API-Key"
# fetch(`/rabbit/${n}`, { headers: { 'X-API-Key': 'aaa' } })
```

No key is needed to load the page.

**Expected:** the secret isn't present in any unauthenticated response.
**Actual:** the working key `aaa` is in the page's JavaScript.

**Impact:** anyone who opens the UI has the key, so the 401 protection (which otherwise works; see [compute-requires-valid-key](properties/compute-requires-valid-key.md)) only stops clients that never looked at the page.

**Open question:** is the key meant to be secret? OpenAPI declares an `APIKeyHeader` security scheme, which suggests it is.

**Related:** the same page also displays the rabbit's source code.

## B6: Trailing-slash redirect downgrades HTTPS to HTTP

**Severity:** High. The API key is sent in cleartext.

**Steps**

```sh
curl -s -o /dev/null -w "%{http_code} %{redirect_url}\n" -H "X-API-Key: aaa" $B/rabbit/5/
# 307 http://api-production-d3790.up.railway.app/rabbit/5
```

**Expected:** a redirect to `https://…/rabbit/5`, or no redirect.
**Actual:** `307` with `Location: http://…`.

**Impact:** clients that follow redirects resend the `X-API-Key` header over plain HTTP. `python-requests` did this in the test run, and the final request got 200.

**Scope:** also happens on `/rabbit-ui/`.

**Likely cause (unconfirmed):** the app builds the redirect URL from the scheme it sees behind the edge proxy, which is HTTP.

## B7: Non-canonical numbers are silently reinterpreted

**Severity:** Medium. A typo becomes a different, valid query.

**Steps**

```sh
curl -s -H "X-API-Key: aaa" $B/rabbit/10_0    # {"input":100,...}
curl -s -H "X-API-Key: aaa" $B/rabbit/1_000   # {"input":1000,...}
curl -s -H "X-API-Key: aaa" $B/rabbit/1.0     # {"input":1,...}
```

**Expected:** 422, as for `1.5`, `1e1` and `0x10`, which are rejected.
**Actual:** 200, with the value reinterpreted.

**Also accepted:** `01`, `001`, `+5`, and leading or trailing spaces and tabs (`%205`, `5%20`, `%09 5`).

**Open question:** which of these lenient forms are intended. Underscores and `.0` are the most surprising.

## B8: Error bodies don't match the published schema

**Severity:** Medium. Clients built from the OpenAPI document break on real errors.

**Steps**

```sh
curl -s -H "X-API-Key: aaa" $B/rabbit/0     # {"detail":"n must be a positive integer."}
curl -s -H "X-API-Key: aaa" $B/rabbit/abc   # {"detail":[{"type":"int_parsing",...}]}
curl -s $B/openapi.json                     # 422 → HTTPValidationError: detail is an array
```

**Expected:** every 422 body has `detail` as an array of `{loc, msg, type}`, and every status code returned is documented.

**Actual:**
- Range errors (`0`, `-1`, `1474`) return `detail` as a **string**.
- 401, 404 and 405 are returned but not documented. `/openapi.json` lists only 200 and 422.

## B9: With duplicate key headers, the first one wins

**Severity:** Low. Order-dependent authentication.

**Steps**

```sh
curl -s -o /dev/null -w "%{http_code}\n" -H "X-API-Key: aaa" -H "X-API-Key: bbb" $B/rabbit/5   # 200
curl -s -o /dev/null -w "%{http_code}\n" -H "X-API-Key: bbb" -H "X-API-Key: aaa" $B/rabbit/5   # 401
```

**Expected:** the same result whatever the header order, preferably 400 or 401 for an ambiguous key.
**Actual:** the first header decides.

**Impact:** behind proxies that add or reorder headers, this can turn into a bypass or a confusing outage.

**Open question:** first-wins may be acceptable. If so, close this as not a bug.

## B10: The UI silently truncates the typed input

**Severity:** Medium. The user sees an answer to a question they didn't ask.

**Steps:** in `$B/rabbit-ui`, enter each value below and press **Ask the rabbit**.

| Typed | Sent to the API | Shown |
| --- | --- | --- |
| `1.9` | 1 | `1` (no warning) |
| `1e3` | 1 | `1` (no warning) |
| `2000` | 2000 | the API's "too large" error; the page doesn't enforce its own `max="1473"` |

**Expected:** the UI sends what was typed or shows an error.
**Actual:** it calls `parseInt(value, 10)` and checks only `!n || n < 1`.

**How verified:** by replaying the page's script logic in Node.js. In a real browser, the `type=number` field may block some values (such as `12abc`) before the script sees them. This is not yet verified in a browser.

## B11: Error responses reveal the internal rabbit service

**Severity:** Medium. A security exposure, but the revealed service can't be reached from the internet.

**Steps:** trigger any failure in the call from the API to the rabbit service. B12 does this reliably: open `$B/rabbit-ui` after the system has been idle for about 10 minutes and press **Ask the rabbit**.

**Expected:** a generic error, such as 502 or 503 with "rabbit service unavailable". The details stay in the server logs.

**Actual:** `500` with the raw exception text as `detail`:

```
HTTPConnectionPool(host='rabbit.railway.internal', port=8080): Max retries exceeded with url: /compute/1 (Caused by NewConnectionError("HTTPConnection(host='rabbit.railway.internal', port=8080): Failed to establish a new connection: [Errno 111] Connection refused"))
```

**Impact:** the response gives away the internal architecture: a second service, its private hostname, port and endpoint path, and that the API uses `python-requests`. The README describes the rabbit service as not exposed.

**Cause (confirmed in source):** `main.py` turns every `requests.RequestException` into `HTTPException(status_code=500, detail=str(exc))`.

**Note:** the 500 is also undocumented in the OpenAPI document (see B8).

## B12: The first request after idle fails while rabbit wakes up

**Severity:** Medium. A user who arrives after a quiet period gets an error instead of an answer, and the next try works.

**Steps:** leave the system idle for at least 10 minutes, then call `$B/rabbit/1` (or use the UI). Call it again right after.

**Expected:** both requests return 200, the first possibly slower.

**Actual:** the first request returns 500 with "Connection refused" (the B11 message). The second returns `{"input":1,"result":1}`.

**Evidence (Railway logs, rabbit service):** the container stops 5 to 10 minutes after its last request and starts again on the next one, with no new deployment:

| Last request (UTC) | Stopping Container | Starting Container |
| --- | --- | --- |
| 2026-12-08 18:16:58 | 18:24:21 | 18:48:39 |
| 2026-12-08 18:49:16 | 18:54:48 | 18:58:59 |
| 2026-12-08 19:05:16 | 19:15:32 | 19:21:27 |
| 2026-12-08 19:22:17 | 19:30:49 | 2026-12-09 06:15:07 |

**Likely cause:** Railway's Serverless (App Sleeping) setting on the rabbit service. Traffic over the private network wakes the container, but the API's request arrives before uvicorn is listening on port 8080. The API doesn't retry. Whether the setting is on has not been checked in the dashboard yet.

**Possible fixes:** turn off Serverless for the rabbit service, or have the API retry connection errors with backoff for 10 to 15 seconds.

---

## Not bugs (checked and behaving well)

- Every way of omitting or faking the key gets 401, and the response is the same for every `n`. Tried: missing, empty, wrong, case-changed, in the query string, `Authorization: Bearer`.
- No input produced a 5xx, including a 5000-digit `n`, a NUL byte and non-ASCII digits. The 500s in B11 and B12 come from the service being idle, not from the input.
- Repeated and parallel requests (30 at a time) return identical bodies.
- Boundaries are enforced: 0 → 422, 1 → 200, 1473 → 200, 1474 → 422.

## Observations (not filed as bugs)

- `OPTIONS` returns 405 and there are no CORS headers, so cross-origin browser clients can't call the API. This matters only if such clients are intended.
- The first request of the session took 3.5 s, against a steady state of ~300 ms. This is possibly a cold start; see B12.
- The 1473 limit sits just below the point where the float calculation overflows, so it looks like a technical ceiling rather than a product rule.
