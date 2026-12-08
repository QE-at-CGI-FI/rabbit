---
sut_path: https://api-production-d3790.up.railway.app
commit: unknown (deployed build, observed black-box; no source consulted)
updated: 2026-12-08
external_references: []
---

# SUT Analysis: Rabbit (black-box)

## Summary

The Rabbit is a deployed web service with one compute endpoint, `GET /rabbit/{n}`, guarded by an `X-API-Key` header, plus a browser UI at `/rabbit-ui` and auto-generated docs (`/docs`, `/redoc`, `/openapi.json`). For every valid `n` (1 to 1473) it returns `{"input": n, "result": r}`, where `r` behaves like the **(n+1)th Fibonacci number** (1, 2, 3, 5, 8, …). Results are exact for `n` ≤ 70 and drift from `n` = 71 onward. At `n` = 1473, only the first 12 of 308 digits are correct. The UI renders the same results through JavaScript numbers and loses further precision from `n` = 80.

This analysis was produced **from the outside only**: HTTP requests to the live system, the HTML and JavaScript it serves, and its published OpenAPI document. Scope answer from the user: *"Live system only"*, so `external_references: []`.

## Method

All observations were made on 2026-12-08 against `https://api-production-d3790.up.railway.app` with key `aaa` (supplied by the user, and also found in the UI's page source).

| Probe set | Requests | What it covered |
| --- | --- | --- |
| Surface | ~10 | `/`, `/rabbit-ui`, `/docs`, `/redoc`, `/openapi.json`, unknown paths |
| Auth | ~20 | missing/empty/wrong/case-changed key, header name case, key in query, Bearer, duplicate headers, auth vs. invalid `n` |
| Methods and paths | ~25 | HEAD/POST/PUT/DELETE/PATCH/OPTIONS, CORS preflight, trailing slash, case, encoding, extra segments |
| Input formats | 41 | leading zeros, sign, whitespace, decimals, exponent, hex/bin/oct, `_` separators, non-ASCII digits, NaN/inf, NUL, huge values, 400- and 5000-digit strings |
| Full sweep | 1473 | every valid `n`, compared with exact integer Fibonacci, with per-request latency (8 parallel clients) |
| Burst | 60 | 30 parallel requests each for `n` = 71 and `n` = 1473 |
| UI channel | n/a | the UI's own JavaScript logic (`parseInt`, `JSON.parse`, `textContent`) replayed in Node.js on the sweep data |

## Attention focuses

### 1. Architecture and data flow

- Ingress is the Railway edge (`Server: railway-hikari`, `x-railway-edge: ams1`). Every response carries `x-railway-request-id`.
- The API looks like FastAPI. Evidence: the Swagger UI at `/docs` and ReDoc at `/redoc` are titled "Rabbit API"; OpenAPI 3.1.0; validation errors use the pydantic v2 shape (`type: int_parsing`, `loc: ["path","n"]`); trailing-slash requests get a 307 redirect.
- The UI page calls `fetch('/rabbit/${n}')` with the header `X-API-Key: aaa` hard-coded in its script, and writes `data.result` (or `data.detail`) into the page.
- The UI page also displays an obfuscated Python script labelled `rabbit.py`, ending in `(1/5**.5)*(((1+5**.5)/2)**(…+1)-((1-5**.5)/2)**(…+1))`. That is Binet's closed-form Fibonacci formula evaluated in floating point. This is consistent with both the off-by-one (`+1` exponent) and the drift from `n` = 71.
- Whether the computation runs in the API process or in a separate internal service **cannot be observed from outside**. See the open questions.

### 2. State management and persistence

No observable state. Identical requests always return identical bodies (1473 sweep values plus 60 burst requests). There is no write endpoint, no session, and no cookies. The service behaves as a pure function of `n` plus the auth check.

### 3. Concurrency model

Thirty parallel identical requests all returned 200 with byte-identical bodies. Latency rose from ~300 ms (median, 8 clients) to 0.7–2.6 s (30 clients), which suggests a bounded worker pool or per-request process cost. No interleaving effects were observed. There is no shared mutable state to race on that is visible from outside.

### 4. Safety guarantees (claimed)

The service makes almost no explicit claims. The OpenAPI summary reads "I take a number and return a number but what am I?". Implicit claims that can be observed:

- The OpenAPI schema types `n` and `result` as `integer`, and declares error bodies as `HTTPValidationError` (an array of objects under `detail`).
- The UI's input field declares `min="1" max="1473"`.
- Error messages state a domain: "n must be a positive integer.", and "n is too large; maximum supported value is 1473."

### 5. Liveness guarantees (claimed)

None are stated. Observed: the first request of the session took 3.5 s (possible cold start); the steady state is ~300 ms; the maximum under a 30-request burst was 2.6 s. No request timed out or failed.

### 6. Bug history and density

No issue tracker in scope. The behaviour observed in this run is the bug history:

| # | Observation | Evidence |
| --- | --- | --- |
| B1 | Results are wrong for every `n` ≥ 71 (1403 of 1473 values). Relative error ~1e-15 to ~5e-14; correct leading digits fall from 14 to 12. | `n=71` → `498454011879265`, exact F(72) = `498454011879264` |
| B2 | The sequence is shifted: `result(n)` = F(n+1), so `n` = 1 and `n` = 2 return 1 and 2 | sweep: 70 values equal F(n+1); only `n` = 1 equals F(n) |
| B3 | Results break the Fibonacci recurrence for 1043 values of `n` | `r(71) ≠ r(70) + r(69)` |
| B4 | The UI shows rounded numbers from `n` = 80 and exponent notation from `n` = 102 | `n=100`: API `573147844013819035648`, UI `573147844013819040000`; `n=1473`: UI `4.992254605478015e+307` |
| B5 | The API key is published in the UI's page source | `headers: { 'X-API-Key': 'aaa' }` |
| B6 | A trailing slash redirects from HTTPS to **plain HTTP** | `GET /rabbit/5/` → `307 Location: http://…/rabbit/5` |
| B7 | Non-canonical numbers are accepted as other numbers | `1_000` → `input: 1000`; `10_0` → `100`; `1.0` → `1` |
| B8 | Error bodies come in two shapes; the range errors don't match the published schema | `{"detail":"n must be a positive integer."}` vs `{"detail":[{…}]}`; 401 isn't documented at all |
| B9 | With two key headers, the first one wins | `X-API-Key: aaa` + `X-API-Key: bbb` → 200; reversed order → 401 |
| B10 | The UI silently truncates input | `parseInt("1.9")` → 1; `parseInt("1e3")` → 1; values > 1473 are sent anyway (only `!n \|\| n < 1` is checked) |

### 7. Existing test strategy

Not observable from outside (scope: live system only).

### 8. Failure and degradation modes

- Invalid input gives 422; unknown paths give 404; wrong methods give 405 (including OPTIONS, so CORS preflight fails and there is no `Access-Control-Allow-Origin` header); a missing or wrong key gives 401.
- A 5000-digit `n` gives 422 `int_parsing_size` (a parser size limit), not 500.
- No 5xx was observed for any input. How the service behaves when its computation fails or times out was **not reachable** from outside.

### 9. External dependencies and integration points

The Railway edge proxy (observed via headers). The Swagger and ReDoc pages load assets from `cdn.jsdelivr.net` (unpinned major `swagger-ui-dist@5`). Any internal service dependency is unknown.

### 10. Product context

A puzzle: "What does the rabbit return?" Users either type a number into the UI or call the API. The user-visible failure modes are a **wrong number** (B1–B3), a **different number in the UI than in the API** (B4), and **confusing errors** (B8, B10).

### 11. Unproven assumptions

- That floating-point Binet is accurate enough. It isn't, beyond `n` = 70.
- That the client can display what the API returns. JavaScript numbers can't, beyond 2^53.
- That 1473 is a meaningful product limit. Its position (just below float overflow for φ^1475/√5 ≈ 1.8e308) suggests a technical ceiling, not a business rule.
- That a key embedded in a public page is a secret.
- That the edge keeps HTTPS on redirects.

### 12. Wildcard

- **The UI publishes the implementation.** It shows `rabbit.py`, which turns this "black-box" exercise into a grey box for anyone who reads the page.
- **The two channels compute the same thing but show different numbers.** Asked whether the rabbit is correct, a UI user and an API user would give different answers.
- **The range limit hides one crash point but not the precision failure.** The 1473 ceiling keeps users away from overflow, yet 95% of the permitted range (71 to 1473) returns wrong values with a 200 status.
- **Fault injection has little to work on.** The system is a stateless pure function, so timing, concurrency and partial failure (the strengths of a fault-injection platform) have little state to act on. See `evaluation/synthesis.md`, bias B-1.

## Assumptions

- The analyst (Claude) had already read this repository's source and tests earlier in the same session, before the black-box run started. Every claim in this scratchbook is backed by a live observation listed above, but the choice of what to probe may have been influenced by that prior knowledge. Treat the probe selection as **not independent**.
- The UI channel was first evaluated by replaying the page's own JavaScript in Node.js. The display results (n = 79, 80, 100, 102 and 1473) and `1.9` → 1 were later confirmed in Playwright's Chromium, WebKit and Firefox, which all show identical text.
- Railway headers are taken at face value as indicators of the hosting setup.

## Open Questions

- Is the intended function F(n) or F(n+1)? `(needs human input)`. Nothing published defines it.
- Is there an internal service behind the API? If so, what happens when it's slow or down? This decides whether partial-failure properties are meaningful.
- Is 1473 a product requirement or a technical workaround?
- Are `1_000`, `1.0`, `+5` and whitespace-padded values meant to be accepted?
