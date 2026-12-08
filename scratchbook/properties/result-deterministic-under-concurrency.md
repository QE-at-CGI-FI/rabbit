# result-deterministic-under-concurrency

## Evidence
- 30 parallel `GET /rabbit/71` → 30 × 200 with 1 distinct body. 30 parallel `GET /rabbit/1473` → 30 × 200 with 1 distinct body.
- Latency under a burst: 0.7–2.6 s, against a median of ~300 ms with 8 clients. Requests queue or contend for something.

## If violated
A response from another request, or a nondeterministic float result, would make every other correctness property unreliable.

## Instrumentation
Status: unknown (black-box). Suggested SUT-side: `Always(response.input == request.n)` at the point where the result is attached to the response.

## Open questions
- Is a worker or process reused across requests? If so, cross-talk is plausible under contention and this becomes P1. If each request is isolated, it stays P2.

### Investigation Log

#### Is any per-request process or worker reused across requests?
- Examined: response headers (only Railway edge headers; no server or worker identifiers), latency distribution under 8 and 30 parallel clients.
- Found: latency increases with concurrency, which is consistent with a bounded pool.
- Not found: any identifier that tells workers apart.
- Conclusion: `(needs human input)`.
