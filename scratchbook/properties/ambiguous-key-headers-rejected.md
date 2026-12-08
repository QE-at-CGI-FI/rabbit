# ambiguous-key-headers-rejected

## Evidence
- `X-API-Key: aaa` then `X-API-Key: bbb` → 200.
- `X-API-Key: bbb` then `X-API-Key: aaa` → 401.
- So the first header wins.

## Why it matters
Behind a proxy that adds or reorders headers, order-dependent auth can become a bypass or a confusing outage.

## Open questions
- Is first-wins acceptable? If yes, this property is invalid and should be dropped.

### Investigation Log

#### Is first-wins acceptable behaviour here?
- Examined: `/openapi.json` (summary: "I take a number and return a number but what am I?"; description: "Do what rabbit.py does."), `/docs`, `/redoc`, `/rabbit-ui` page text and script, all error messages.
- Found: no statement of intended behaviour on this point.
- Conclusion: `(needs human input)`.
