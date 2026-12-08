---
sut_path: https://api-production-d3790.up.railway.app
commit: unknown (deployed build, observed black-box; no source consulted)
updated: 2026-12-08
external_references: []
---

# Lens 1: Platform Fit

## Summary
Only 5 of the 20 properties need state a deterministic test can't reach. The rest are fully decided by a fixed input corpus or a one-time sweep.

## Per-property assessment
| Property | Needs fault injection? | Note |
| --- | --- | --- |
| `result-is-exact-fib-n-plus-1`, `result-satisfies-recurrence`, `result-strictly-increasing`, `upper-bound-request-completes` | No | A 1473-request sweep decides each one completely. The defect is deterministic float arithmetic. |
| `valid-range-returns-integer-result`, `out-of-range-rejected-with-422`, `only-canonical-integers-accepted`, `input-echo-is-parsed-value`, `error-bodies-match-published-schema` | No | Contract tests with a fixed corpus. |
| `auth-checked-before-input-validation`, `api-key-not-published-to-clients`, `ambiguous-key-headers-rejected`, `redirects-stay-on-https` | No | Static, deterministic checks. |
| `ui-shows-api-result-exactly`, `ui-input-domain-matches-api` | No | Deterministic replay of the UI's JavaScript. |
| `result-deterministic-under-concurrency` | **Yes** | Scheduling and contention: the platform's sweet spot. **Underestimated at P2.** |
| `no-client-input-causes-5xx` | **Partly** | The input corpus is deterministic. Overload and restart combinations are not. |
| `service-recovers-after-burst` | **Yes** | Liveness under pauses and restarts. |
| `compute-failure-yields-clean-5xx` | **Yes** | Partial failure, if a separate component exists. |
| `compute-requires-valid-key` | **Partly** | A fail-open check during the startup window is a timing question. |

## Flags
- Most of the catalog is unit or contract territory. That's correct for where the defects are, but it isn't where a fault-injection platform adds value.
- `result-deterministic-under-concurrency` should be P1 for a platform run.
- No property covers the startup window. The first request took 3.5 s, and requests during a restart are unexplored.
