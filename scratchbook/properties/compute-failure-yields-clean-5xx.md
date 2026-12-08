# compute-failure-yields-clean-5xx

## Evidence
- No request shape triggered a failure path. No 5xx was observed.
- The UI shows that the computation is a script (`rabbit.py`). Whether it runs in-process, as a subprocess or in a separate service is not observable.

## Why it is in the catalog
If a separate component exists, its failure is the main partial-failure scenario for this system, and the place where a fault-injection platform adds the most.

## Instrumentation
Status: unknown (black-box). Suggested SUT-side: `Reachable("compute failure handled")` in the error branch, and `Unreachable("result returned after compute failure")`.

## Open questions
- Is there a separate component?

### Investigation Log

#### Is there a separate compute component to inject faults into?
- Examined: response headers, latency profile, error bodies, the 404 on `/compute/5`.
- Found: nothing that reveals internal hops. `/compute/5` is not public.
- Conclusion: `(needs human input)`.
