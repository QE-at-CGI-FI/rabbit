# requests-during-startup-eventually-succeed

## How it was found
Evaluation gap G-1 (`evaluation/coverage-balance.md`, `evaluation/platform-fit.md`): no property covered the startup window.

## Evidence
- The first request of the run (`GET /rabbit/5`, no key) took 3,501 ms. Later requests took ~300–700 ms. This is consistent with a cold start or connection setup, but could also be TLS or DNS warm-up on the client side.
- Restarting the deployed service isn't possible black-box, so startup behaviour wasn't observed directly.

## Instrumentation
Status: unknown (black-box). Suggested SUT-side: `Reachable("service ready")` when the service starts accepting requests, as an anchor for exploration after a restart.

## Open questions
- What does a request get while the service is starting?

### Investigation Log

#### What does a request get while the service is starting: a queue, a 502 from the edge, or a hang?
- Examined: latency of the first and later requests; response headers.
- Found: one slow first request (3.5 s) that still returned a normal response.
- Not found: any way to trigger a restart from outside.
- Conclusion: `(needs human input)`.
