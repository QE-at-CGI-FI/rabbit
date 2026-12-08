# no-client-input-causes-5xx

## Evidence
- About 100 malformed, edge-case or hostile requests (formats, methods, paths, headers, 5000-digit values, NUL): no 5xx.
- 1473 sweep requests plus 60 burst requests: no 5xx.

## Exploration
Overload, restart during a request, or a slow internal dependency are the realistic ways to get a 5xx. That makes this a property where a fault-injection platform adds value.

## Instrumentation
Status: unknown (black-box). Suggested SUT-side: `Unreachable` in any unhandled-exception handler.

## Open questions
None.
