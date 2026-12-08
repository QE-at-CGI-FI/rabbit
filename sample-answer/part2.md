# Sample answer: Part 2, architecture and testing focus

This is one possible answer. The reasoning matters more than the exact choices, and a different context (who the users are, what the numbers are used for) could reasonably lead to a different focus.

## Architecture

![Architecture, risks and testing focus](architecture.drawio.png)

The diagram source is [architecture.drawio](architecture.drawio). The PNG embeds the diagram too, so it can be opened and edited in draw.io directly.

A request travels like this:

1. A user opens the **UI** (`/rabbit-ui`) in a **browser**, or an API client calls the API directly.
2. The **API** container (`main.py`) checks the `X-API-Key` header, validates `n` (1 to 1473), and forwards the request over Railway's private network.
3. The **rabbit** container (`rabbit_service.py`) validates `n` again and runs `rabbit.py` as a separate Python process.
4. The **logic** (`rabbit.py`) prints the result, which travels back as JSON to the client.

The six layers, from the inside out:

| # | Layer | What it is |
| --- | --- | --- |
| 1 | Logic | `rabbit.py`: obfuscated code that computes F(n+1) with Binet's formula, using floating-point numbers |
| 2 | API | `main.py` and `rabbit_service.py`: FastAPI endpoints, authentication, validation |
| 3 | UI | The `rabbit-ui` page: HTML and JavaScript served by the API |
| 4 | Browser | Where the UI runs: Chrome, Safari and so on, with their own number handling and rendering |
| 5 | Container | Two `python:3.12-slim` images, which pin the Python version the logic runs on |
| 6 | Hosting | Railway: public HTTPS endpoint, private network between the containers, environment variables |

Several of these were hard to see from the outside. From the black box you find the API, the UI and the browser. You infer that some logic exists. The second container, the private network and the pinned Python version only become visible in the repository.

## How Part 1 inputs map to layers

| Input | Handled in | Notes |
| --- | --- | --- |
| Value of `n` | API (validation), logic (result) | Validated twice: in `main.py` and in `rabbit_service.py`. The UI's field also declares `min="1" max="1473"`, so the limit lives in three places. |
| API key | API | Compared with `API_SECRET`, which defaults to `aaa` |
| Method and path | API (FastAPI routing) | |
| Channel | UI and browser | The UI adds `parseInt` on the way in and JavaScript number parsing on the way out |
| Environment | Container and hosting | Same images locally and on Railway |
| Python version | Container | **An input you can't vary from the outside.** See the Container risks. |

## Risks per layer

### 1. Logic: high focus

- **Wrong results from `n = 71`.** Binet's formula with floats is exact only up to about 2^53. From `n = 71` the returned integers are approximations that look correct. This is the most important bug: nothing errors, it's just wrong.
- **Overflow at 1474.** The float calculation overflows (`OverflowError: Result too large`). The API's limit of 1473 exists to hide this, so the limit is a symptom, not a requirement.
- **Off by one.** It returns F(n+1), so the sequence starts 1, 2, 3, 5 instead of the rabbit problem's 1, 1, 2, 3, 5. Called directly, `rabbit.py 0` returns 1, and so does `rabbit.py 1`. The README's challenge is to fix this while keeping the code's shape.
- **Depends on Python internals.** The code finds built-in functions (`print`, `int`, `map` and others) by their *position* in Python's internal dictionaries. That order is not a stable guarantee. On Python 3.14 the script crashes with `AttributeError: 'str' object has no attribute '__dict__'`. This also explains the README's question about running natively on Windows: a different local Python version is enough to break it, and the containers hide this by pinning 3.12.

### 2. API: medium focus

- The limits `1` and `1473` are duplicated in three places (UI, API, compute service). If one changes, the others may not.
- Two error formats: a string for range errors, a list of objects for type errors.
- Lenient parsing: `007`, `+5`, `5.0`, `1_000` and a leading space are accepted. That's harmless here, but unspecified.
- One shared key, and authentication happens before validation, so unauthenticated users learn nothing about valid input.
- Results up to 308 digits are sent as JSON *numbers*. Many JSON clients parse numbers as 64-bit floats, so a correct value can still be damaged on the client side.

### 3. UI: medium focus

- The API key is written into the page's JavaScript, so it's public.
- `parseInt` silently truncates: `1.9` becomes `1`.
- The page shows the source code, which gives away the answer to a curious user.
- Layout and fonts at different screen sizes and zoom levels.

### 4. Browser: high focus

- JavaScript numbers can't represent large integers exactly. From `n = 78` the UI shows rounded digits, and from `n = 102` it shows exponent notation such as `1.5005205362069012e+21`. Even if the logic were fixed, **the UI would still show wrong numbers**. This risk lives in the browser layer, so API tests alone can't find it.
- The number field renders differently in Chrome and Safari.

### 5. Container: medium focus

- The Python version is part of the behaviour, because the logic depends on Python internals. Upgrading the base image from 3.12 to 3.14 would break every request.
- The `api` image copies `rabbit.py` only to display it in the UI. If the files drift apart, the UI would show code that isn't what runs.
- Each request starts a new Python process, which is slow and could limit how much load the service handles.

### 6. Hosting: low focus

- `API_SECRET` appears not to be set on Railway: the default key `aaa` works on the deployed API.
- The compute service has no authentication and relies on the private network to stay unreachable.
- Deployment is manual (`railway up`) and not linked to git, so what's deployed may differ from what's in the repository.

These are real, but they're configuration checks that rarely change. A smoke test after deployment covers most of them.

## Proposed testing focus

### Where to put exploratory testing

1. **Logic, across the whole input range.** Compare results with an exact Fibonacci calculation for every `n` from 1 to 1473. It's cheap (a few minutes) and it's how the `n = 71` problem is found. Sampling a few values would likely miss it.
2. **Browser and UI, with large values.** Compare what the UI shows with what the API returns. This is the only place to find the display problem.
3. **Runtime variation.** Run `rabbit.py` on other Python versions and operating systems. It shows how fragile the logic is, and why the container matters.

### Where to put automated tests, and what kind

| Test | Layer | Why |
| --- | --- | --- |
| Exact results for all `n` from 1 to 1473 against a reference implementation, run on `rabbit.py` directly | Logic | Catches the precision bug and any regression. It runs fast without the network, so it can run on every change. |
| `rabbit.py` on the Python versions you might upgrade to | Container | Turns "works on my machine" into a known compatibility range before the base image changes. |
| Boundaries `0`, `1`, `1473`, `1474` and one invalid type through the API | API | Keeps the three copies of the limits consistent |
| Missing and wrong key return `401` | API | Cheap, and protects the one security control |
| UI shows exactly the API's digits for a large `n` | Browser | The only test that finds display bugs. Expensive, so keep just one or two. |
| Post-deploy smoke test: one known value on the deployed URL | Hosting | Confirms the deployed version works and is wired up correctly |

**If only five tests could stay:** the exhaustive logic check, the Python-version check, the API boundaries, the missing-key check, and one UI large-number check.

### What not to test, and why

- **Many small known values through the API.** The existing pytest suite checks `n = 1 … 10` twice through the network. These tests are slow and can't find any of the important bugs. One known value is enough at the API level.
- **Generated, property-based testing through the API** (Schemathesis) beyond a single run. It is good at finding schema and status-code inconsistencies, such as the two error formats, but it knows nothing about Fibonacci, so it can't tell a wrong number from a right one.
- **Hosting internals.** Railway's networking is the platform's responsibility. Test that the configuration is right, not that the platform works.

## Insight

The original tests point at the layer that's easiest to reach (the API) and at the input range where everything works (`n` up to 10). The serious risks are at the two ends of the stack: the logic, where the numbers go wrong, and the browser, where correct numbers would be displayed wrong. Thinking in layers shows why tests that pass can still leave the most important risks untested.
