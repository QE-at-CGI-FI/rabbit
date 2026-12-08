# result-is-exact-fib-n-plus-1

## How it was found
Full sweep of n = 1..1473 (8 parallel clients), compared with an exact integer Fibonacci oracle.

## Evidence
- 70 of 1473 values equal F(n+1) exactly: n = 1..70. Only n = 1 equals F(n), because F(1) = F(2) = 1.
- From n = 71 every value is wrong. For example, `GET /rabbit/71` → `498454011879265`, but F(72) = `498454011879264`.
- Relative error is ~2e-15 at n = 71 and ~4.9e-14 at n = 1473. Correct leading digits: 14 of 15 (n = 71), 14 of 21 (n = 100), 13 of 105 (n = 500), 12 of 308 (n = 1473).
- Mechanism, as visible from outside: the UI displays the script, which ends in Binet's formula `(1/5**.5)*(phi**(n+1) - psi**(n+1))` evaluated with floats. A double carries about 16 significant digits, which matches the drift starting near F(72) ≈ 5e14 and the overflow ceiling just above n = 1473.

## If violated
Users get a wrong number with a 200 status. Nothing in the response indicates reduced precision.

## Instrumentation
Instrumentation status: **unknown (black-box)**. No codebase was scanned (see `existing-assertions.md`). Treat the suggestion below as a proposal to check against the source.
Suggested: an `Always` in the workload only. Black-box comparison against an exact oracle is enough.

## Open questions
- **F(n) or F(n+1)?** If F(n) is intended, every value is wrong (shifted) and the oracle changes to `fib(n)`. If F(n+1) is intended, only n ≥ 71 is wrong. Either way the precision defect remains.

### Investigation Log

#### Is the intended function F(n+1), as observed, or F(n)?
- Examined: `/openapi.json` (summary: "I take a number and return a number but what am I?"; description: "Do what rabbit.py does."), `/docs`, `/redoc`, `/rabbit-ui` page text and script, all error messages.
- Found: no statement of intended behaviour on this point.
- Not found: any specification, example or test vector.
- Conclusion: `(needs human input)`.
