---
sut_path: https://api-production-d3790.up.railway.app
commit: unknown (deployed build, observed black-box; no source consulted)
updated: 2026-12-08
external_references: []
---

# Deployment Topology

## Summary

The topology observed from outside is a client, then the Railway edge proxy, then a single public HTTP service. Anything behind that service is not visible. The minimal test topology below contains only what the black-box evidence supports, plus one **conditional** container to add if an internal compute service is confirmed.

```text
+--------------------+      +-----------------------+      +--------------------------+
| workload client    | ---> | rabbit-api            | -?-> | rabbit-compute           |
| (HTTP driver,      | <--- | (public HTTP: /rabbit,| <-?- | (CONDITIONAL: only if an |
|  UI-logic replay)  |      |  /rabbit-ui, /docs)   |      |  internal service exists)|
+--------------------+      +-----------------------+      +--------------------------+
```

## Components

| Container | Image source | Role | Runs | Connections | Replicas |
| --- | --- | --- | --- | --- | --- |
| `workload` | New Dockerfile (Python + `requests`; Node.js to replay the UI's JavaScript) | Client | Signals readiness, then sleeps; the test platform runs test-template commands such as `parallel_driver_sweep`, `singleton_driver_formats` and `eventually_ui_matches_api` | → `rabbit-api:8000` | 1 |
| `rabbit-api` | The deployed service's image (**to be obtained**: not visible from outside) | Service (SUT entrypoint) | The HTTP API and UI | ← workload; → `rabbit-compute` if present | 1 |
| `rabbit-compute` | Unknown | Service (conditional) | Whatever performs the calculation, if it's a separate process | ← `rabbit-api` | 1 |

The Railway edge is **left out**: it's hosting infrastructure, not the SUT. Observations that depend on it (the HTTPS-to-HTTP redirect, B6) are checked against the deployed URL instead. See `properties/redirects-stay-on-https.md`.

## Why this is minimal

- No database, cache or queue was observed (the service is a stateless pure function), so there are no dependency containers.
- One API replica is enough, because there's no replication or coordination to exercise.
- A separate compute container is worth adding only if it exists. If it does, it is the **only** network link where partial-failure faults (latency, drop, crash) have something to act on.

## Assumptions

- The public HTTP service can be run as a container. This can't be verified black-box.

## Open Questions

- Is there an internal compute service? `(needs human input)`. This decides whether `rabbit-compute` exists and whether the partial-failure properties apply.
- Where is the deployable image for `rabbit-api`? `(needs human input)`.
