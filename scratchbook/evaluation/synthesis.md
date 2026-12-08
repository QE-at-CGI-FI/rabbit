---
sut_path: https://api-production-d3790.up.railway.app
commit: unknown (deployed build, observed black-box; no source consulted)
updated: 2026-12-08
external_references: []
---

# Evaluation Synthesis

## Summary

The evaluation used single-agent mode: all four lenses were run in sequence by the orchestrator. Evidence is in `platform-fit.md`, `coverage-balance.md`, `implementability.md` and `wildcard.md`. Findings: **2 refinements** (applied), **1 gap** (filled with one property), **2 biases** (for a human to decide).

## Findings

| ID | Finding | Source | Category | Action |
| --- | --- | --- | --- | --- |
| R-1 | `result-deterministic-under-concurrency` is the correctness property where fault injection matters most. P2 underestimates it. | Platform fit | Refinement | **Applied:** raised to P1 in the catalog. |
| R-2 | `redirects-stay-on-https` was observed at the Railway edge, which the test topology leaves out, so inside the test topology it may pass vacuously. | Implementability | Refinement | **Applied:** marked as a deployed-environment check in the catalog's Exploration Angle. |
| G-1 | No property covers startup or cold start (first request 3.5 s; restart behaviour unknown). | Coverage balance, platform fit | Gap | **Filled:** added `requests-during-startup-eventually-succeed` (Liveness, `Sometimes`), with an evidence file and a relationships entry. The catalog now has 21 properties. One property in an existing category, so no re-evaluation is needed. |
| B-1 | **The catalog is weighted towards deterministic checks.** 15 of 21 properties are fully decided by a sweep or a fixed corpus. The main defect (wrong results for n ≥ 71) is invisible to fault injection. | Platform fit, wildcard | **Bias** | **Escalated:** see below. |
| B-2 | **The analyst wasn't independent.** Prior exposure to the source may have steered which probes were tried. | Wildcard | **Bias** | **Escalated:** see below. |
| n/a | `compute-failure-yields-clean-5xx` is blocked by the unknown topology. | Implementability | (Open question, not a finding category) | Left in the catalog with a `(needs human input)` question. |

## Biases for human judgment

### B-1: Is a fault-injection platform the right tool for the rabbit?

- **Evidence:** `platform-fit.md` gives 15 of 21 properties as "No" or deterministic. The highest-impact defects (precision, offset, UI rounding, key exposure, HTTPS downgrade) are all found by one sweep and a static scan.
- **Decision needed:** either
  1. accept the catalog mainly as a **deterministic CI suite** (sweep plus contract plus security scan) and run only the availability cluster (cluster 5 in `property-relationships.md`) on the fault-injection platform; or
  2. keep a full fault-injection plan, knowing most of its search budget will go to properties that can't fail differently under faults.
- **Recommendation:** option 1.

### B-2: Probe selection may be biased by prior knowledge

- **Evidence:** the analyst read this repository's source and tests earlier in the same session, before the black-box run.
- **Decision needed:** whether these findings are good enough for the purpose. If the goal is to show *what is discoverable from outside*, for example as a reference for the exercise, a blind second pass by someone without that exposure would give an honest baseline.

## Remaining open questions requiring human input

1. F(n) or F(n+1)? (`result-is-exact-fib-n-plus-1`)
2. Is 1473 a product limit or a technical ceiling? (`out-of-range-rejected-with-422`)
3. Which lenient numeral forms are intended? (`only-canonical-integers-accepted`)
4. Should the error schema or the responses change? (`error-bodies-match-published-schema`)
5. Is the API key meant to be secret? (`api-key-not-published-to-clients`)
6. Is first-wins for duplicate key headers acceptable? (`ambiguous-key-headers-rejected`)
7. What latency budget applies? (`service-recovers-after-burst`)
8. Is there a separate compute component? (`compute-failure-yields-clean-5xx`, `deployment-topology.md`)
9. What does a request get during startup? (`requests-during-startup-eventually-succeed`)
10. Is a worker or process reused across requests? (`result-deterministic-under-concurrency`)
