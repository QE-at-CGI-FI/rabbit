# ui-shows-api-result-exactly

## Evidence
The UI's own script does `const data = await res.json(); out.textContent = data.result;`. Replaying that in Node.js on the sweep responses:
- n ≤ 79: identical text.
- n = 80: API `37889062373144008`, UI `37889062373144010`. This is the first divergence.
- n = 100: API `573147844013819035648`, UI `573147844013819040000`.
- n = 102: API `1500520536206901248000`, UI `1.5005205362069012e+21`. This is the first exponent notation.
- n = 1473: UI `4.992254605478015e+307`.
- 1393 of 1473 values differ.

## If violated
Two channels give two answers. Exploratory testers using only the UI draw different conclusions from those using only the API.

## Open questions
None. (Real-browser confirmation is a nice-to-have; `textContent = number` uses the same `Number::toString` in every engine.)
