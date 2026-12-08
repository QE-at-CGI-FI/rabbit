# out-of-range-rejected-with-422

## Evidence
- `0`, `-0`, `-1`, `-5`, `-99999999999999999999999` → 422 `"n must be a positive integer."`
- `1474`, `9223372036854775807`, `9223372036854775808`, `99999999999999999999999`, a 400-digit value → 422 `"n is too large; maximum supported value is 1473."`
- A 5000-digit value → 422 `int_parsing_size` (a different, parser-level message).

## Open questions
- **Product limit or technical ceiling?** φ^1475/√5 is about 1.8e308, the largest value a double can hold, so 1473 looks like the last n before float overflow. If it is a technical ceiling, fixing the precision bug (for example with exact integers) could remove or raise the limit, and this property's bounds would change.

### Investigation Log

#### Is 1473 a product requirement or a technical ceiling?
- Examined: `/openapi.json` (summary: "I take a number and return a number but what am I?"; description: "Do what rabbit.py does."), `/docs`, `/redoc`, `/rabbit-ui` page text and script, all error messages.
- Found: no statement of intended behaviour on this point.
- Found: the UI field declares `max="1473"`; the error message says "maximum supported value", which suggests a capability limit rather than a rule.
- Conclusion: `(needs human input)`.
