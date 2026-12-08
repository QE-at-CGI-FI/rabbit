---
sut_path: https://api-production-d3790.up.railway.app
commit: unknown (deployed build, observed black-box; no source consulted)
updated: 2026-12-08
external_references: []
---

# Lens 4: Wildcard

Covered elsewhere: platform fit (lens 1), coverage gaps (lens 2), observability (lens 3).

## Findings
1. **The frame may be wrong for this SUT.** The skill assumes a stateful, distributed system. The rabbit is a pure function behind an HTTP wrapper. Its most serious defect (wrong numbers for 95% of the accepted range) is invisible to fault injection and is found completely by a one-minute sweep. A human needs to decide whether a fault-injection platform is the right tool here, or whether the catalog should mainly feed deterministic CI checks.
2. **Fixes are coupled.** Fixing the precision bug with exact integers likely changes the 1473 limit, which changes `out-of-range-rejected-with-422` and the UI's `max`. The catalog should say this explicitly. It does, in `property-relationships.md` cluster 1.
3. **The UI publishes the implementation**, so "black-box" analysis isn't really black-box for anyone who reads the page. It's not a property, but it affects how to judge the exercise and the key's secrecy.
4. **The analyst wasn't independent.** Prior exposure to the source (recorded under Assumptions in `sut-analysis.md`) may have steered probe selection towards known defects. A truly blind second pass would be needed to measure how discoverable these findings are from outside.
