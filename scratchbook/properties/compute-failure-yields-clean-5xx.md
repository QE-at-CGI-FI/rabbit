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

#### Answered from the source (white-box, after mutation testing)
- Examined: `main.py`, `rabbit_service.py`, and the surviving mutants from `mutation/run.sh main`. The mutants that changed the `except requests.RequestException` branch, its status code 500 and the upstream `timeout=10` all survived, because no test makes the compute service fail.
- Found: yes, a separate component exists (`rabbit_service.py` at `RABBIT_SERVICE_URL`). When it is unreachable, the API returns 500 with `detail=str(exc)`, which contains the internal host, port and path, for example `HTTPConnectionPool(host='rabbit.railway.internal', port=8080): Max retries exceeded with url: /compute/5 (...)`. A 5xx from the compute service leaks its URL the same way through `raise_for_status()`.
- Conclusion: the property is **violated**. The failure gives a 5xx, but not a clean one. Reproduced in-process with `TestClient` and an unreachable `RABBIT_SERVICE_URL`; not reproduced against the deployed system, which would need the compute service to fail.
