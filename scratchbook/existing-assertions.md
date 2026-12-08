---
sut_path: https://api-production-d3790.up.railway.app
commit: unknown (deployed build, observed black-box; no source consulted)
updated: 2026-12-08
external_references: []
---

# Existing Assertions

## Summary

**Not scanned.** This run's scope was "live system only", so no codebase was searched for test-platform SDK assertions (`Always`, `Sometimes`, `Reachable`, `Unreachable` or equivalents). SDK assertions aren't visible over HTTP, so their presence or absence is **unknown**, not "none".

For every property in `property-catalog.md`, the instrumentation status is therefore recorded as *unknown (black-box)*. Suggested SUT-side assertion points are written as proposals to check against the source when that becomes in scope.

## Assumptions

- The deployed build is the build that would be instrumented.

## Open Questions

- Does the deployed build include any test-platform SDK? `(needs human input)`. It can't be determined from HTTP responses.
