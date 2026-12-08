# error-bodies-match-published-schema

## Evidence
- `/openapi.json` declares only `200` and `422`. The 422 schema is `HTTPValidationError`: `detail` is an array of `{loc, msg, type}`.
- Range errors: `{"detail": "n must be a positive integer."}`, a **string**, not an array.
- Parse errors: `{"detail": [{"type": "int_parsing", ...}]}`, which matches the schema.
- 401 `{"detail": "Invalid or missing API key."}`, 404 and 405 are returned but not documented.

## If violated
Generated clients or schema validators fail on legitimate error responses.

## Open questions
- Should the schema change, or the responses?

### Investigation Log

#### Should the schema change to fit the responses, or the responses to fit the schema?
- Examined: `/openapi.json` (summary: "I take a number and return a number but what am I?"; description: "Do what rabbit.py does."), `/docs`, `/redoc`, `/rabbit-ui` page text and script, all error messages.
- Found: no statement of intended behaviour on this point.
- Conclusion: `(needs human input)`. This is a design decision.
