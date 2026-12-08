# only-canonical-integers-accepted

## Evidence (all with a valid key)
| Path value | Status | `input` |
| --- | --- | --- |
| `01`, `001` | 200 | 1 |
| `+5` | 200 | 5 |
| ` 5`, `5 `, `%205`, `%09 5` | 200 | 5 |
| `1.0` | 200 | 1 |
| `1_000` | 200 | **1000** |
| `10_0` | 200 | **100** |
| `1.5`, `5.`, `1e1`, `0x10`, `0b101`, `0o7`, `١٢`, `５`, `²`, `NaN`, `inf`, `%00` | 422 | n/a |
| `5;x` | 422 | n/a |

## If violated
Typos become different valid queries. `10_0` answers for 100 and `1_000` for 1000.

## Open questions
- Which lenient forms are intended? If leading zeros and whitespace are acceptable, narrow the property to the `_` and `.0` forms.

### Investigation Log

#### Which lenient forms are intended?
- Examined: `/openapi.json` (summary: "I take a number and return a number but what am I?"; description: "Do what rabbit.py does."), `/docs`, `/redoc`, `/rabbit-ui` page text and script, all error messages.
- Found: no statement of intended behaviour on this point.
- Found: OpenAPI types `n` as `integer` with no `pattern`.
- Conclusion: `(needs human input)`.
