---
sut_path: https://api-production-d3790.up.railway.app
commit: unknown (deployed build, observed black-box; no source consulted)
updated: 2026-12-08
external_references: []
---

# Property Relationships

## Summary

There are five clusters. The largest share a single root cause, floating-point Fibonacci, so fixing it would resolve several properties at once.

## Clusters

### 1. Float precision (one root cause)

`result-is-exact-fib-n-plus-1`, `result-satisfies-recurrence`, `upper-bound-request-completes`, `out-of-range-rejected-with-422`

- Binet's formula with doubles causes both the drift from n = 71 and, most likely, the ceiling at 1473.
- **Dominance:** `result-is-exact-fib-n-plus-1` dominates `result-satisfies-recurrence` whenever the intended offset is known. The recurrence property is the fallback while the F(n) / F(n+1) question is open.
- **Coupling:** a fix with exact integers would probably move the 1473 limit, so `out-of-range-rejected-with-422` must be revisited together with any precision fix.

### 2. Channel consistency (JavaScript numbers)

`ui-shows-api-result-exactly`, `ui-input-domain-matches-api`, `result-is-exact-fib-n-plus-1`

- The UI's errors sit on top of the API's: from n = 80 the UI is wrong relative to an API that is already wrong.
- Fixing the API precision does **not** fix the UI. Values above 2^53 still can't be shown exactly through `JSON.parse`. These are independent defects that only look alike.

### 3. Input interpretation

`only-canonical-integers-accepted`, `input-echo-is-parsed-value`, `ui-input-domain-matches-api`, `out-of-range-rejected-with-422`

- Both channels reinterpret what the user typed: the API turns `1_000` into 1000, and the UI turns `1.9` into 1. `input-echo-is-parsed-value` is the detector for the API side, and the UI has none.

### 4. Credential exposure

`api-key-not-published-to-clients`, `redirects-stay-on-https`, `compute-requires-valid-key`, `ambiguous-key-headers-rejected`, `auth-checked-before-input-validation`

- **Dominance:** while `api-key-not-published-to-clients` is violated, the other auth properties protect very little. The key is public anyway.
- `redirects-stay-on-https` matters more once the key really is secret.

### 5. Availability under stress

`result-deterministic-under-concurrency`, `no-client-input-causes-5xx`, `service-recovers-after-burst`, `compute-failure-yields-clean-5xx`, `requests-during-startup-eventually-succeed` (added in evaluation, gap G-1)

- These are the only properties where fault injection (pauses, restarts, bursts, a slow dependency) explores states a deterministic sweep can't reach.
- `compute-failure-yields-clean-5xx` depends on the topology question (is there a separate compute component?).

### Standalone

`result-strictly-increasing`, `valid-range-returns-integer-result`, `error-bodies-match-published-schema`: cheap regression guards with no strong coupling.
