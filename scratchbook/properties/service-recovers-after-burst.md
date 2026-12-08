# service-recovers-after-burst

## Evidence
- Steady state: median ~300 ms, p95 ~364 ms, max 1171 ms (8 parallel clients, 1473 requests).
- 30 parallel requests: 0.7–2.6 s.
- First request of the session: 3.5 s (likely a cold start).

## Exploration
Bursts combined with pauses and restarts of the service. This fits a fault-injection platform well.

## Open questions
- What latency budget is acceptable? The threshold in the invariant (1000 ms) is a placeholder.

### Investigation Log

#### What latency budget is acceptable?
- Examined: `/openapi.json` (summary: "I take a number and return a number but what am I?"; description: "Do what rabbit.py does."), `/docs`, `/redoc`, `/rabbit-ui` page text and script, all error messages.
- Found: no statement of intended behaviour on this point.
- Conclusion: `(needs human input)`.
