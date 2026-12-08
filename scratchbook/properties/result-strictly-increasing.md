# result-strictly-increasing

## Evidence
- Sweep: r(1) = 1, r(2) = 2, and r(n) < r(n+1) for every n from 2 to 1472.

## Why keep a property that holds
It detects regressions such as clamping, saturation or `inf`/`nan` handling near the upper bound, which the precision bug already makes likely.

## Instrumentation
Workload-only. Status: unknown (black-box).

## Open questions
None.
