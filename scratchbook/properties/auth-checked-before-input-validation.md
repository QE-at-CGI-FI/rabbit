# auth-checked-before-input-validation

## Evidence
- No key + `n=0` → 401; no key + `n=abc` → 401; wrong key + `n=1474` → 401. The same body every time.

## Open questions
None.
