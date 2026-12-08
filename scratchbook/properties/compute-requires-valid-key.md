# compute-requires-valid-key

## Evidence → all 401 `"Invalid or missing API key."`
- No header; empty value; `bbb`; `AAA`; `aaaa`; `?X-API-Key=aaa` in the query; `Authorization: Bearer aaa`.
- Accepted: `X-API-Key: aaa`, `x-api-key: aaa` (header names are case-insensitive per HTTP), and ` aaa ` (whitespace is trimmed per HTTP).

## Exploration
Startup and restart windows: does the check fail open before configuration has loaded?

## Instrumentation
Status: unknown (black-box). Suggested SUT-side: `Always(key_verified)` immediately before the computation runs.

## Open questions
None.
