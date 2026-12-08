---
sut_path: https://api-production-d3790.up.railway.app
commit: unknown (deployed build, observed black-box; no source consulted)
updated: 2026-12-08
external_references: []
---

# Property Catalog: Rabbit (black-box)

## Summary

The catalog has 21 properties in 5 categories (20 from discovery, plus 1 added to fill a gap found in evaluation). Every **Observed** status comes from the 2026-12-08 run against the live system (see `sut-analysis.md`, "Method"). **VIOLATED** means a concrete request already breaks the property; the evidence file gives the request.

| Slug | Cat. | Type | Assertion | Priority | Observed |
| --- | --- | --- | --- | --- | --- |
| `result-is-exact-fib-n-plus-1` | A | Safety | Always | P1 | **VIOLATED** n ≥ 71 |
| `result-satisfies-recurrence` | A | Safety | Always | P2 | **VIOLATED** n ≥ 71 |
| `result-strictly-increasing` | A | Safety | Always | P3 | holds |
| `result-deterministic-under-concurrency` | A | Safety | Always | P1 | holds |
| `valid-range-returns-integer-result` | B | Safety | Always | P2 | holds |
| `out-of-range-rejected-with-422` | B | Safety | Always | P2 | holds |
| `only-canonical-integers-accepted` | B | Safety | Always | P2 | **VIOLATED** `1_000`, `1.0` |
| `input-echo-is-parsed-value` | B | Safety | Always | P3 | holds |
| `no-client-input-causes-5xx` | B | Safety | Always | P1 | holds |
| `error-bodies-match-published-schema` | B | Safety | Always | P2 | **VIOLATED** |
| `compute-requires-valid-key` | C | Safety | Always | P1 | holds |
| `auth-checked-before-input-validation` | C | Safety | Always | P3 | holds |
| `api-key-not-published-to-clients` | C | Safety | Unreachable | P1 | **VIOLATED** |
| `ambiguous-key-headers-rejected` | C | Safety | Always | P2 | **VIOLATED** (if intended) |
| `redirects-stay-on-https` | C | Safety | Always | P2 | **VIOLATED** |
| `ui-shows-api-result-exactly` | D | Safety | Always | P1 | **VIOLATED** n ≥ 80 |
| `ui-input-domain-matches-api` | D | Safety | Always | P2 | **VIOLATED** |
| `service-recovers-after-burst` | E | Liveness | Sometimes(cond) | P2 | holds (30-request burst) |
| `compute-failure-yields-clean-5xx` | E | Safety | AlwaysOrUnreachable | P2 | not reachable black-box |
| `upper-bound-request-completes` | E | Reachability | Reachable | P3 | reached |
| `requests-during-startup-eventually-succeed` | E | Liveness | Sometimes(cond) | P2 | not reachable black-box |

---

## A. Result correctness

The core function. Covers whether the number is right, consistent with itself, and stable.

### result-is-exact-fib-n-plus-1: Results equal the exact (n+1)th Fibonacci number

| | |
|---|---|
| **Type** | Safety |
| **Property** | For every accepted `n`, `result` equals F(n+1) computed with exact integers. |
| **Invariant** | `Always(resp.result == fib_exact(n+1))` in the workload after each 200 response. `Always`, because correctness must hold for every request, not just eventually. |
| **Exploration Angle** | Mostly deterministic: the full 1..1473 sweep already finds every violation. The fault-injection angle: does a retry, timeout or overload path ever return a different (cached, partial, default) value? |
| **Why It Matters** | This is the product. Today 1403 of 1473 accepted inputs return a wrong number with status 200. |

**Open Questions:**

- Is the intended function F(n+1), as observed, or F(n)? `(needs human input)`

### result-satisfies-recurrence: Results obey r(n) = r(n−1) + r(n−2)

| | |
|---|---|
| **Type** | Safety |
| **Property** | For 3 ≤ n ≤ 1473, `result(n) == result(n−1) + result(n−2)`. |
| **Invariant** | `Always(r[n] == r[n-1] + r[n-2])` over triples collected by the workload. Unlike the exact-value check, this one is independent of which Fibonacci offset is intended. |
| **Exploration Angle** | Parallel drivers request the three values in random interleavings, so a stale or mixed-up response would also break the relation. |
| **Why It Matters** | An oracle-free check that keeps working even if the F(n) / F(n+1) question is answered the other way. It's violated for 1043 values of n. |

**Open Questions:**

- None

### result-strictly-increasing: Results grow with n

| | |
|---|---|
| **Type** | Safety |
| **Property** | For 2 ≤ n < 1473, `result(n) < result(n+1)`. |
| **Invariant** | `Always(r[n] < r[n+1])`. A weak invariant that stays true despite the float drift, and fails loudly if the output degrades to overflow or saturation. |
| **Exploration Angle** | Guards against regressions such as a fix that clamps or saturates near the upper bound. |
| **Why It Matters** | Cheap sanity check. It holds today, with r(1) = 1 and r(2) = 2. |

**Open Questions:**

- None

### result-deterministic-under-concurrency: The same n always gives the same body

| | |
|---|---|
| **Type** | Safety |
| **Property** | Concurrent and repeated requests for the same `n` return byte-identical 200 bodies. |
| **Invariant** | `Always(body == first_body_seen[n])`, kept per `n` in workload memory across parallel drivers. |
| **Exploration Angle** | This is where the test platform can add value: thread or process scheduling, worker-pool saturation and restarts. Could a response under contention come from another request? |
| **Why It Matters** | 60 burst requests (30 parallel each for n = 71 and n = 1473) gave identical bodies. Mixing up responses under load would be a serious defect. Raised to P1 in evaluation: of the correctness properties, this is the one where a fault-injection platform adds the most (see `evaluation/platform-fit.md`). |

**Open Questions:**

- Is any per-request process or worker reused across requests? `(needs human input)`. This affects how likely cross-talk is.

## B. Input contract

What the API accepts, how it rejects, and what it reports.

### valid-range-returns-integer-result: Every n in 1..1473 gets 200 with an integer result

| | |
|---|---|
| **Type** | Safety |
| **Property** | For every canonical integer `n` with 1 ≤ n ≤ 1473 and a valid key, the response is 200 with `{"input": n, "result": <integer>}`. |
| **Invariant** | `Always(status == 200 && isinstance(result, int))`. |
| **Exploration Angle** | Under load or restart, accepted requests must still succeed, with no 500 or 502 from the edge. |
| **Why It Matters** | 1473 of 1473 succeeded. This is the availability side of the contract. |

**Open Questions:**

- None

### out-of-range-rejected-with-422: Values outside 1..1473 are rejected

| | |
|---|---|
| **Type** | Safety |
| **Property** | Integers below 1 or above 1473 give 422 with a message naming the limit, and never a result. |
| **Invariant** | `Always(status == 422 && "result" not in body)` for n ∈ {0, −1, 1474, 2^63, 10^23, …}. |
| **Exploration Angle** | Boundary pairs 0/1 and 1473/1474, plus very large and negative values. |
| **Why It Matters** | It holds. The limit is the only thing between users and the overflow region. |

**Open Questions:**

- Is 1473 a product requirement or a technical ceiling? `(needs human input)`

### only-canonical-integers-accepted: Non-canonical numerals are rejected

| | |
|---|---|
| **Type** | Safety |
| **Property** | Only strings matching `^[1-9][0-9]*$` are accepted as `n`. Other numerals (`1_000`, `1.0`, `+5`, `01`, whitespace) are rejected. |
| **Invariant** | `Always(status == 422)` for a fixed corpus of non-canonical numerals. |
| **Exploration Angle** | Deterministic corpus. Little test-platform value (see `evaluation/platform-fit.md`). |
| **Why It Matters** | `1_000` silently becomes 1000 and `10_0` becomes 100. A typo becomes a different, valid query. |

**Open Questions:**

- Which lenient forms are intended (leading zeros? `+`? whitespace?)? `(needs human input)`

### input-echo-is-parsed-value: `input` echoes the integer that was computed

| | |
|---|---|
| **Type** | Safety |
| **Property** | `resp.input` equals the integer value the service used, and `result` corresponds to that value. |
| **Invariant** | `Always(resp.result == oracle(resp.input))`, which ties the echo to the computation rather than to the raw path text. |
| **Exploration Angle** | Lets a client detect a silent reinterpretation such as `1_000` becoming 1000. |
| **Why It Matters** | It holds. It's the client's only signal that its input was reinterpreted. |

**Open Questions:**

- None

### no-client-input-causes-5xx: No request shape produces a server error

| | |
|---|---|
| **Type** | Safety |
| **Property** | No combination of path, header, method or value gives a 5xx response. |
| **Invariant** | `Always(status < 500)` across a fuzzed corpus that includes 5000-digit values, NUL, non-ASCII digits and duplicate headers. |
| **Exploration Angle** | Combine fuzzed inputs with load and restarts. Overload is the realistic route to a 5xx. |
| **Why It Matters** | None observed. A 5000-digit value gives 422 `int_parsing_size`. Any 5xx would be a crash or an unhandled path. |

**Open Questions:**

- None

### error-bodies-match-published-schema: Error responses follow the OpenAPI contract

| | |
|---|---|
| **Type** | Safety |
| **Property** | Every 4xx body validates against the schema published for that status in `/openapi.json`, and every returned status is documented. |
| **Invariant** | `Always(validate(body, openapi[status]))`. |
| **Exploration Angle** | Deterministic; contract testing. |
| **Why It Matters** | Range errors return `detail` as a string, while the schema says an array of objects. 401 isn't documented. Clients that parse errors per the schema will break. |

**Open Questions:**

- Should the schema change to fit the responses, or the responses to fit the schema? `(needs human input)`

## C. Security and transport

### compute-requires-valid-key: No result without the correct key

| | |
|---|---|
| **Type** | Safety |
| **Property** | A request without exactly the correct key never receives a `result`. |
| **Invariant** | `Always(status == 401)` for missing, empty, wrong, case-changed or query-string keys and `Authorization: Bearer`. |
| **Exploration Angle** | Restarts and config reloads: does the key check ever fail open during startup? |
| **Why It Matters** | It holds for every variant tried. |

**Open Questions:**

- None

### auth-checked-before-input-validation: Unauthenticated callers learn nothing about n

| | |
|---|---|
| **Type** | Safety |
| **Property** | Without a valid key, every `n`, valid or not, gives the same 401. |
| **Invariant** | `Always(status == 401 && body == AUTH_ERROR)` for invalid key × {0, abc, 1474, 5}. |
| **Exploration Angle** | Deterministic. |
| **Why It Matters** | It holds. It prevents probing the input domain without credentials. |

**Open Questions:**

- None

### api-key-not-published-to-clients: The API secret never appears in a public response

| | |
|---|---|
| **Type** | Safety |
| **Property** | No unauthenticated response body contains the API key. |
| **Invariant** | `Unreachable("api key found in public response")`, checked by scanning every unauthenticated body. `Unreachable`, because this state must never occur. |
| **Exploration Angle** | Deterministic scan of `/rabbit-ui`, `/docs`, `/redoc`, `/openapi.json` and error bodies. |
| **Why It Matters** | `/rabbit-ui` contains `'X-API-Key': 'aaa'`, which makes the key effectively public and makes `compute-requires-valid-key` meaningless in practice. |

**Open Questions:**

- Is the key meant to be secret, or only a speed bump for the exercise? `(needs human input)`

### ambiguous-key-headers-rejected: Duplicate key headers aren't resolved silently

| | |
|---|---|
| **Type** | Safety |
| **Property** | A request with more than one `X-API-Key` header is rejected, or at least treated the same whatever the header order. |
| **Invariant** | `Always(status(a,b) == status(b,a))` for duplicate-header pairs. |
| **Exploration Angle** | Header handling through proxies. The Railway edge may merge or reorder headers. |
| **Why It Matters** | Observed: `aaa, bbb` → 200 and `bbb, aaa` → 401, so the first header wins. With an edge proxy that adds headers, order sensitivity can become a bypass. |

**Open Questions:**

- Is first-wins acceptable behaviour here? `(needs human input)`

### redirects-stay-on-https: Redirects never downgrade the scheme

| | |
|---|---|
| **Type** | Safety |
| **Property** | Every redirect served over HTTPS points to an HTTPS URL. |
| **Invariant** | `Always(location.startswith("https://"))` for every 3xx response. |
| **Exploration Angle** | Deterministic. Trailing-slash variants of every route. **Deployed-environment check:** the downgrade was seen at the Railway edge, which the test topology leaves out, so run this against the deployed URL (see `evaluation/implementability.md`). |
| **Why It Matters** | `GET /rabbit/5/` → `307 Location: http://…/rabbit/5`. A client that follows it sends the API key in cleartext. |

**Open Questions:**

- Does the edge upgrade the `http://` hop back to HTTPS? It wasn't followed in this run, and an upgrade would leak the key on the first hop anyway.

## D. UI channel

### ui-shows-api-result-exactly: The UI displays the same digits as the API

| | |
|---|---|
| **Type** | Safety |
| **Property** | For every n, the text the UI shows equals the decimal string of the API's `result`. |
| **Invariant** | `Always(ui_text(n) == str(api_result(n)))`. |
| **Exploration Angle** | Deterministic, run through the UI's own JavaScript. |
| **Why It Matters** | They differ from n = 80 (1393 values). From n = 102 the UI shows exponent notation, and at n = 1473 it shows `4.992254605478015e+307`. The two channels give different answers to the same question. |

**Open Questions:**

- None

### ui-input-domain-matches-api: The UI sends what the user typed, or refuses

| | |
|---|---|
| **Type** | Safety |
| **Property** | The UI either sends the value the user entered or shows an error. It never silently sends a different number. |
| **Invariant** | `Always(sent_n == typed_value || error_shown)`. |
| **Exploration Angle** | Deterministic: `1.9`, `1e3`, `12abc`, and values above 1473. |
| **Why It Matters** | `parseInt` turns `1.9` into 1 and `1e3` into 1, and the user sees an answer to a question they didn't ask. The page doesn't enforce its `max="1473"`; values above it are sent to the API, which returns its error message. |

**Open Questions:**

- Does the browser's `type=number` field already block some of these values before `parseInt` sees them? This wasn't tested in a real browser.

## E. Availability and failure handling

### service-recovers-after-burst: Latency returns to normal after load

| | |
|---|---|
| **Type** | Liveness |
| **Property** | After a burst of parallel requests ends, a single request eventually completes within the steady-state latency. |
| **Invariant** | `Sometimes(post_burst_latency_ms < 1000)`. `Sometimes`, because recovery must happen at least once per timeline, not on every request. |
| **Exploration Angle** | Bursts combined with process pauses and restarts. Strong fit for a fault-injection platform. |
| **Why It Matters** | Steady state ~300 ms; 30 parallel requests → up to 2.6 s; the first request was 3.5 s (cold start). |

**Open Questions:**

- What latency budget is acceptable? `(needs human input)`

### compute-failure-yields-clean-5xx: Internal failures surface as clean, non-leaky errors

| | |
|---|---|
| **Type** | Safety |
| **Property** | If the computation fails or times out internally, the response is a 5xx JSON error that doesn't contain stack traces or internal hostnames. It never returns 200 with a fabricated result. |
| **Invariant** | `AlwaysOrUnreachable(status >= 500 && no_internal_details(body))` on the failure path. The path may never run in a timeline, but whenever it runs the condition must hold. |
| **Exploration Angle** | Kill, pause or slow down the compute component (if it's separate) mid-request. This is the main target for fault injection. |
| **Why It Matters** | It couldn't be triggered from outside. If a separate compute service exists, this is where partial failures happen. |

**Open Questions:**

- Is there a separate compute component to inject faults into? `(needs human input)`

### upper-bound-request-completes: The largest accepted n is served

| | |
|---|---|
| **Type** | Reachability |
| **Property** | A request for n = 1473 completes with 200 in every timeline that issues it. |
| **Invariant** | `Reachable("n=1473 served")`, which marks the most expensive and most error-prone path for the platform to explore around. |
| **Exploration Angle** | Combine with bursts and restarts. The largest values are where float overflow sits closest. |
| **Why It Matters** | It's reached today. It anchors the precision cluster at its worst point (12 of 308 digits correct). |

**Open Questions:**

- None

### requests-during-startup-eventually-succeed: The service becomes available after a (re)start

| | |
|---|---|
| **Type** | Liveness |
| **Property** | After the service starts or restarts, a valid request eventually gets 200 with the correct result, and no request during startup gets a wrong 200. |
| **Invariant** | `Sometimes(status == 200 within startup window)` for liveness, together with the existing `Always` correctness properties applied to every 200 received during startup. `Sometimes`, because availability must be reached at least once after each restart. |
| **Exploration Angle** | Restart the service mid-workload. Requests that land before readiness should fail cleanly, not hang and not return wrong results. |
| **Why It Matters** | Added during evaluation (gap G-1). The first request of the session took 3.5 s, likely a cold start. Startup behaviour is otherwise unexplored. |

**Open Questions:**

- What does a request get while the service is starting: a queue, a 502 from the edge, or a hang? `(needs human input)`

## Assumptions

- The workload can carry an exact integer Fibonacci oracle. This is trivial in Python.
- UI properties are checked by replaying the page's JavaScript, not by driving a browser.

## Open Questions

- The catalog is weighted towards deterministic correctness, because that is where the observed defects are. See bias B-1 in `evaluation/synthesis.md`.
