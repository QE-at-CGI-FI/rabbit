---
sut_path: https://api-production-d3790.up.railway.app
commit: unknown (deployed build, observed black-box; no source consulted)
updated: 2026-12-08
external_references: []
---

# Lens 3: Implementability

## Summary
19 of 20 properties can be observed from the workload alone, with an exact-integer oracle in Python and Node.js to replay the UI script. One is blocked by an unknown topology.

## Flags
- `compute-failure-yields-clean-5xx`: **can't be implemented** until someone confirms whether a separate compute component exists to fault. It's blocked on the topology open question.
- `redirects-stay-on-https`: the downgrade was observed at the deployed edge. The planned topology leaves out the Railway edge, so inside the test topology this property may pass vacuously. **It should be marked as a deployed-environment check.**
- `ui-shows-api-result-exactly`: needs Node.js in the workload image. Already planned in `deployment-topology.md`.
- `service-recovers-after-burst`: the 1000 ms threshold is a placeholder. The property can be implemented, but it's only meaningful once a budget is agreed.
- `api-key-not-published-to-clients`: implement as a scan of unauthenticated responses for the configured key value. The workload needs the key as configuration.
