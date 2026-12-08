# input-echo-is-parsed-value

## Evidence
- `/rabbit/1_000` → `input: 1000`; `/rabbit/%35` → `input: 5`; `/rabbit/1.0` → `input: 1`. The `result` matches the echoed `input` (same as `/rabbit/1000`, `/rabbit/5`, `/rabbit/1`).

## Why
The echo is the client's only way to detect reinterpretation (see `only-canonical-integers-accepted`).

## Open questions
None.
