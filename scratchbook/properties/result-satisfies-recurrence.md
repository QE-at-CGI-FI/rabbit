# result-satisfies-recurrence

## How it was found
Derived from the sweep, as an oracle-free check.

## Evidence
- `r(n) != r(n-1) + r(n-2)` for 1043 of the 1471 values with n ≥ 3. The first are n = 71, 72, 76, 77, 78, 79, 80, 81.
- It holds for every n ≤ 70.
- Not every n ≥ 71 breaks it: floating-point rounding occasionally makes the three values add up.

## If violated
The output isn't even internally consistent, so a client can detect the defect without knowing the intended offset.

## Instrumentation
Workload-only. Status: unknown (black-box).

## Open questions
None.
