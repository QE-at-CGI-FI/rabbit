# Sample answer: Part 1, functionality from the outside

This is one possible answer, not the only correct one. It was built by sending requests to the deployed API and the UI, and organising what came back by **input** rather than by request.

## Input catalogue

### Input 1: the value `n` in `/rabbit/{n}`

| Class | Example values | What happens |
| --- | --- | --- |
| Below range | `0`, `-1` | `422` with `"n must be a positive integer."` |
| Valid, correct result | `1` … `70` | `200` with `{"input": n, "result": …}` |
| Valid, **wrong result** | `71` … `1473` | `200`, but the result is off. See observation 1. |
| Above range | `1474`, `99999999999999999999999` | `422` with `"n is too large; maximum supported value is 1473."` |
| Not an integer | `abc`, `1.5`, `1e2`, `٥` | `422` with a different error format: a list of validation errors instead of a string |
| Unusual but accepted | `007`, `+5`, `%205` (a leading space), `5.0`, `1_000` | `200`. The value is normalised, so `007` comes back as `"input": 7`. |

Boundaries found: `0|1` (positive integers only), `70|71` (where the results start to go wrong), and `1473|1474` (the upper limit).

### Input 2: the API key

| Class | Example | What happens |
| --- | --- | --- |
| Correct header | `X-API-Key: aaa` | Request is processed |
| Missing header | none | `401` with `"Invalid or missing API key."` |
| Wrong value | `X-API-Key: AAA` | `401`, so the value is case-sensitive |
| Key as query parameter | `?api_key=aaa` | `401`, so only the header works |

Authentication is checked **before** `n` is validated: `/rabbit/abc` without a key returns `401`, not `422`.

### Input 3: the HTTP method and path

| Class | Example | What happens |
| --- | --- | --- |
| `GET /rabbit/{n}` | | The only working operation |
| Other method | `POST /rabbit/5` | `405 Method Not Allowed` |
| Missing `n` | `GET /rabbit/` | `404 Not Found` |
| Other paths | `/docs`, `/openapi.json`, `/rabbit-ui` | Documentation and the UI, no key needed |

### Input 4: the channel (UI or API)

The UI at `/rabbit-ui` calls the same API, but it adds its own handling of both input and output:

- **Input:** the UI reads the field with `parseInt`, so `1.9` becomes `1`. Empty or non-positive input is rejected in the browser before any request is sent. Values above `1473` are passed through, and the API's error message is shown.
- **Output:** the UI's script (`res.json()`) parses the JSON number as a JavaScript `Number`, so large results don't look the same as in the API (see observation 3).
- The page also displays the source code of the calculation. That's a reference that gives away the answer to anyone who reads it.

### Input 5: the environment (local or deployed)

The same code runs in both, as two containers built from the same Dockerfiles. The deployed API accepts `aaa`, which is also the key the code falls back to when no secret is configured. So on Railway the secret is either not set or set to that same default. From the outside you can't tell which, but either way it isn't secret.

## Description of the functionality

`GET /rabbit/{n}` takes a positive integer `n` from 1 to 1473 and returns `{"input": n, "result": r}`, where `r` is the **(n+1)th Fibonacci number**:

| n | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| result | 1 | 2 | 3 | 5 | 8 | 13 | 21 | 34 | 55 | 89 |

The name points to Fibonacci's rabbit problem: how many pairs of rabbits are there after *n* months? A request needs the header `X-API-Key: aaa`.

How the hypothesis was tested: the first values suggested Fibonacci. The hypothesis then made predictions for larger `n`, and comparing them with an exact calculation falsified "it returns Fibonacci numbers" from `n = 71` onwards.

## Observations

1. **Wrong results from n = 71.** `rabbit(71)` returns `498454011879265`, but the correct value is `498454011879264`. From there on every result is an approximation. For example, `rabbit(77)` returns `8944394323791488` instead of `8944394323791464`. The values look plausible, so the error is easy to miss unless you check them independently.
2. **Off by one, or not?** The rabbit problem gives 1, 1, 2, 3, 5, … pairs for months 1, 2, 3, …. The API returns 1, 2, 3, 5, …, so either the sequence starts one step late or `n` means something other than "month". With no spec this is a question, not a bug.
3. **The UI shows different numbers than the API.** The UI's script reads the result as a JavaScript number, which can't represent integers above 2^53 exactly. The correct values pass that limit at F(79), from `n = 78`, but the API's own (already inexact) values for `n = 78` and `79` happen to survive the conversion, so the UI first shows different digits from the API at `n = 80`: for `n = 100` the API says `573147844013819035648` and the UI says `573147844013819040000`. From `n = 102` the UI switches to exponent notation, such as `1.5005205362069012e+21`. At `n = 1473` the API returns 308 digits and the UI shows `4.992254605478015e+307`.
4. **Two error formats.** Range errors return `detail` as a string, while type errors return `detail` as a list of objects. A client has to handle both.
5. **Lenient parsing.** `007`, `+5`, a leading space, `5.0` and `1_000` are all accepted. `5.0` is accepted but `1.5` is not. None of this is wrong, but nothing says it's intended either.
6. **The key isn't secret.** The same key `aaa` is written in the UI's JavaScript, so anyone can read it from the page source. Authentication keeps out nobody who has opened the UI.
7. **The upper limit 1473 looks arbitrary.** Nothing in the response explains it. It turns out to be where the calculation overflows (Part 2), which is a technical limit, not a business rule.
8. **The UI's number field differs by browser.** Chromium shows the up and down arrows only when the pointer is over the field. WebKit (Safari's engine) and Firefox show them all the time, each in its own style. This is cosmetic, but it changes how a user might enter values. Checked in Playwright's Chromium, WebKit and Firefox, not in Safari itself.

## Automated checks worth keeping

- One known value from the "correct" range, such as `rabbit(10) == 89`.
- An **exact** check in the problem range: `rabbit(71) == 498454011879264` (fails today), plus the largest value: `rabbit(1473)` compared with an exact Fibonacci calculation.
- The boundaries: `0`, `1`, `1473`, `1474`.
- Missing key and wrong key give `401`.

The repo's original API tests (`tests/`) check result values only for `n` from 1 to 10, and `n = 1473` only for its status code, so they can't detect observations 1 and 3. The unit tests added later (`unit-tests/`) do catch observation 1, as known-bug (xfail) tests.
