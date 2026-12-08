# api-key-not-published-to-clients

## Evidence
- `GET /rabbit-ui` (no authentication) returns a script with `fetch(`/rabbit/${n}`, { headers: { 'X-API-Key': 'aaa' } })`.
- The key that the user supplied for this run is the same value.

## If violated
Anyone who opens the UI has the key, so the 401 protection only stops clients that never looked at the page.

## Open questions
- Is the key meant to be secret? If it's only a speed bump for an exercise, lower to P3. If it's meant to protect anything, this is the top security finding.

### Investigation Log

#### Is the key meant to be secret, or only a speed bump for the exercise?
- Examined: `/openapi.json` (summary: "I take a number and return a number but what am I?"; description: "Do what rabbit.py does."), `/docs`, `/redoc`, `/rabbit-ui` page text and script, all error messages.
- Found: no statement of intended behaviour on this point.
- Found: OpenAPI declares an `APIKeyHeader` security scheme, which signals intent to protect.
- Conclusion: `(needs human input)`.
