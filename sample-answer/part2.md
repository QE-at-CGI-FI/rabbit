# Sample answer: Part 2, architecture and testing focus

This is one possible answer. The reasoning matters more than the exact choices, and a different context (who the users are, what the numbers are used for) could reasonably lead to a different focus.

## Architecture

![Architecture, risks and testing focus](architecture.drawio.png)

| # | Layer | Known bugs | Tools showcased in this repo | Type of tool |
| --- | --- | --- | --- | --- |
| 1 | Logic | 6 | pytest on the script (`unit-tests/test_rabbit_script.py`)<br>ApprovalTests (`unit-tests/test_rabbit_approval.py`)<br>cosmic-ray on `rabbit.py` (`mutation/`) | Unit tests, example-based (script in, stdout out)<br>Approval test (whole output compared with a reference file)<br>Mutation testing: checks that the tests above fail when the code changes |
| 2 | API | 5 | FastAPI `TestClient` (`unit-tests/test_rabbit_service.py`, `unit-tests/test_main.py`)<br>pytest + requests (`tests/test_rabbit.py`)<br>Schemathesis (`tests/test_schemathesis.py`)<br>Bruno (`bruno/`)<br>REST Client (`rest-client/read.http`)<br>Swagger UI (`/docs`)<br>cosmic-ray on `main.py` and `rabbit_service.py` (`mutation/`) | In-process component test<br>Example-based API tests over HTTP<br>Generative, property-based from the OpenAPI schema<br>Request collection with assertions (git-first)<br>Manual request sending<br>Manual exploration from the API docs<br>Mutation testing: checks that the tests above fail when the code changes |
| 3 | UI | 9 | axe-core + playwright-cli (`a11y-audits/rabbit-ui/`)<br>Bombadil (`bombadil/spec.ts`) | Automated accessibility scan plus scripted keyboard and focus checks<br>Generative, property-based UI testing in a real browser (random typing, clicks, Enter and reloads, checked against the raw API responses) |
| 4 | Browser | 2 | pytest-playwright + Pillow (`tests/test_ui_visual.py`), Chromium and WebKit | Visual regression (screenshot comparison per browser engine) |
| 5 | Container | 2 | tox (`tox.ini`), Python 3.10–3.14<br>k6 (`k6/rabbit.js`)<br>Docker Compose (`docker-compose.yml`)<br>hadolint and Trivy (`container-scan/`) | Runtime matrix: same tests on each Python version<br>Timing and two-simultaneous-users check<br>Local copy of the deployed environment<br>Static checks of how the images are built: Dockerfile lint, security misconfigurations, and known vulnerabilities and secrets in the built images |
| 6 | Hosting | 3 | pytest, Bruno, REST Client and k6, pointed at the deployed URL (`BASE_URL`, Bruno's `deployed` environment) | The same tools, retargeted as a post-deploy smoke test |
| | **Total** | **27** | | |

Each known bug is counted once, in the lowest layer where a test can find it (see [Known bugs by layer](#known-bugs-by-layer)). Other symptoms of a bug already counted are merged into its row, and risks that aren't bugs today are listed separately and not counted (see [Risks, not counted](#risks-not-counted)). Tools are listed under the layer they test, not the layer they send requests through: k6 calls the API, but what it measures is the cost of starting a Python process per request, and tox varies the Python version the container pins, which is how the Python 3.14 crash in the logic is found. Mutation testing tests the tests rather than the system, so it belongs to the layer whose code it changes: logic and API. It can't reach the other layers. The UI's HTML and JavaScript live inside a Python string in `main.py`, which cosmic-ray leaves alone, and the browser, container and hosting layers have no Python code to change.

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
| 4 | Browser | Where the UI runs: Chrome, Safari and so on. Number handling is the same in all of them; form controls and rendering differ. |
| 5 | Container | Two `python:3.12-slim` images, which pin the Python version the logic runs on |
| 6 | Hosting | Railway: public HTTPS endpoint, private network between the containers, environment variables, and the logs it collects from both containers |

Several of these were hard to see from the outside. From the black box you find the API, the UI and the browser. The logic is visible too, because the UI displays `rabbit.py`, but from outside you can't tell where it runs. The second container, the private network and the pinned Python version only become visible in the repository.

## What isn't in this architecture

What's missing from the architecture is worth talking about as much as what's in it. In most systems, **data** is the most valuable thing, and a large share of the testing protects its integrity. This system has almost none:

| Not in this architecture | What that means here |
| --- | --- |
| Database or other persistence | Nothing is stored. Each request computes its answer from `n` and forgets it. No files are written and nothing is cached. |
| User data | No accounts, sessions, cookies or personal data. The only identity is one shared API key, which is the same for every client. |
| Application logs | The code logs nothing of its own. Logs do exist, but at the hosting layer: Railway collects stdout and stderr from both containers (uvicorn's access lines, container starts and stops, tracebacks) and keeps them for a limited time, so they're in the architecture picture under Hosting. They're what showed the sleeping rabbit service. Nobody designed them as a record: they hold no results, only the path, so they can't show whether an answer was right. |
| Monitoring and alerting | No metrics and no alerts. A failure is noticed only when a user sees it. |
| State between requests | Two requests can't affect each other through stored data. The Enter race is about the order the answers arrive in, not about shared state. |

So the usual data questions have nothing to point at: nothing can be corrupted, lost in a restart, leaked from storage, migrated wrongly or restored from a bad backup. That's also why the sleeping rabbit service costs only one failed request: restarting a container loses nothing.

The integrity question doesn't go away, it moves. **The only data this system produces is its answer**, so protecting data integrity here means checking that the answer is right and that every layer passes it on unchanged. That's where the serious bugs are: the logic computes wrong values from `n = 71`, and the UI changes correct values from `n = 80`. A data-centred tester looking for a database finds nothing to test. Asking "where could the data be damaged?" leads straight to the logic and the UI.

Statelessness also makes testing cheaper: no test data to set up or clean up, tests can run in any order and in parallel, and the same `n` always gives the same answer. That's what makes the exhaustive check of every `n` from 1 to 1473 practical.

## How Part 1 inputs map to layers

| Input | Handled in | Notes |
| --- | --- | --- |
| Value of `n` | API (validation), logic (result) | Validated twice: in `main.py` and in `rabbit_service.py`. The UI's field also declares `min="1" max="1473"`, so the limit lives in three places. |
| API key | API | Compared with `API_SECRET`, which defaults to `aaa` |
| Method and path | API (FastAPI routing) | |
| Channel | UI and browser | The UI adds `parseInt` on the way in and JavaScript number parsing on the way out |
| Environment | Container and hosting | Built from the same Dockerfiles locally and on Railway. Railway runs whatever was last uploaded with `railway up`, which may not match git. |
| Python version | Container | **An input you can't vary from the outside.** See the Container risks. |

## Risks per layer

### 1. Logic: high focus

- **Wrong results from `n = 71`.** Binet's formula with floats is exact only while its rounding error stays below 0.5. A float carries about 16 significant digits, and the error inside `φ^(n+1)` and `1/√5` grows with the result, so it crosses 0.5 at `n = 71`. That result is about 5×10^14, well **below** 2^53 (about 9×10^15), so "floats are exact up to 2^53" doesn't apply here. From `n = 71` the returned integers are approximations that look correct. This is the most important bug: nothing errors, it's just wrong.
- **Overflow at 1474.** The float calculation overflows (`OverflowError: Result too large`). The API's limit of 1473 exists to hide this, so the limit is a symptom, not a requirement.
- **Off by one.** It returns F(n+1), so the sequence starts 1, 2, 3, 5 instead of the rabbit problem's 1, 1, 2, 3, 5. Called directly, `rabbit.py 0` returns 1, and so does `rabbit.py 1`. The README asks whether it can be fixed while keeping the code's shape.
- **Depends on Python internals.** The code finds what it needs by *position*. First it takes the 7th name in its own module globals (`vars()`) and expects it to be `__builtins__`. Then it picks built-in functions (`getattr`, `map`, `len`, `int`, `print`, `__import__`, `chr`, `sum`, `zip`) by their index in the builtins dictionary. Neither order is guaranteed. On Python 3.14 the script crashes with `AttributeError: 'str' object has no attribute '__dict__'`: 3.14 no longer puts `__annotations__` in module globals, so the 7th name becomes `__file__`, a string. Verified on 3.12 and 3.13 (work) and 3.14 (crashes). This is a likely explanation for the README's remark that it fails natively on Windows, where a recent Python install would be 3.14, but that wasn't tested on Windows. The containers hide the problem by pinning 3.12.

### 2. API: medium focus

- The limits `1` and `1473` are duplicated in three places (UI, API, compute service). If one changes, the others may not.
- Two error formats: a string for range errors, a list of objects for type errors.
- Lenient parsing: `007`, `+5`, `5.0`, `1_000` and a leading space are accepted. That's harmless here, but unspecified.
- One shared key, and authentication happens before validation, so unauthenticated users learn nothing about valid input.
- Results up to 308 digits are sent as JSON *numbers*. Many JSON clients parse numbers as 64-bit floats, so a correct value can still be damaged on the client side.

### 3. UI: high focus

- The page reads results with `res.json()`, which turns them into JavaScript numbers. Integers above 2^53 lose precision, so from `n = 80` the UI shows different digits from the API, and from `n = 102` it shows exponent notation such as `1.5005205362069012e+21`. Even if the logic were fixed, **the UI would still show wrong numbers**. The mistake is in the page's own code, so API tests alone can't find it, but a browser isn't needed either: running the page's script logic against API responses is enough.
- The API key is written into the page's JavaScript, so it's public.
- `parseInt` silently truncates: `1.9` becomes `1`.
- Pressing Enter starts a new request even while one is running, and the page shows whichever answer arrives last. If the answers come back out of order, the output answers an earlier question than the one in the field.
- The page shows the source code, which gives away the answer to a curious user.
- The page has no favicon, so the browser's own request for `/favicon.ico` gets a 404 and the tab shows a blank icon.
- Layout and fonts at different screen sizes and zoom levels. At phone widths the `rabbit.py` panel is clipped and has to be scrolled sideways.

### 4. Browser: low focus

- Every browser runs the UI's number handling the same way, so the display bug above isn't browser-specific. Testing more browsers doesn't find more of it.
- What the browser *does* own is rendering and form controls. The number field's arrows differ between engines, and layout problems such as the clipped code panel only exist once something lays the page out. These can't be found by reading the HTML or running its script; they need a browser to show up.
- Keyboard behaviour differs too. With its default settings, WebKit's Tab key stops only at the input and skips the button and the code block, as Safari does unless "Press Tab to highlight each item" is turned on. Whether the code block itself fails in Safari (accessibility finding F5) is still open.

### 5. Container: medium focus

- The Python version is part of the behaviour, because the logic depends on Python internals. Upgrading the base image from 3.12 to 3.14 would break every request.
- The `api` image copies `rabbit.py` only to display it in the UI. If the files drift apart, the UI would show code that isn't what runs.
- Each request starts a new Python process, which is slow and could limit how much load the service handles.
- How the images are built. Both run as root, the pip packages aren't pinned, and the base image brings its own known vulnerabilities. A container scanner (Trivy) reports these without running a single request.

### 6. Hosting: low focus

- `API_SECRET` appears not to be set on Railway: the default key `aaa` works on the deployed API.
- The compute service has no authentication and relies on the private network to stay unreachable.
- Deployment is manual (`railway up`) and not linked to git, so what's deployed may differ from what's in the repository.
- The rabbit service stops when idle and starts again on the next request. That first request fails, because the API doesn't wait or retry.

These are real, but they're configuration checks that rarely change. A smoke test after deployment covers most of them.

## Known bugs by layer

Every known bug, placed in the **lowest layer where it can be found**: the innermost layer where a test can still see it. Finding a bug lower down is cheaper and faster, and it points straight at the cause. Testing only higher up means each bug is mixed in with everything above it.

Sources:

- **P1-x:** Part 1 observations ([part1.md](part1.md)).
- **B-x:** the black-box bug report ([scratchbook/bugs.md](../scratchbook/bugs.md)).
- **A11y F-x:** the accessibility audit ([a11y-audits/rabbit-ui/audit-summary.md](../a11y-audits/rabbit-ui/audit-summary.md)).
- **xfail:** a known-bug test in `unit-tests/`, or in `tests/test_schemathesis.py` for the API schema bugs.
- **Schemathesis:** the generated tests in `tests/test_schemathesis.py`, run locally and against the deployed API.
- **Bombadil:** the property-based UI run in `bombadil/spec.ts` (Chromium, local), which checks the UI properties from the scratchbook catalog.
- **Mutation:** cosmic-ray runs in `mutation/`. A surviving mutant isn't a bug in the system; it points at code no test watches, which is where to look next.
- **Container scan:** hadolint and Trivy in `container-scan/` (Dockerfile lint, `trivy config` and `trivy image`, run locally on both images).
- **Visual:** the screenshot tests in `tests/test_ui_visual.py` (Chromium and WebKit, 1280 px and 375 px), plus follow-up checks in Chromium, WebKit and Firefox at 320, 375, 768 and 1280 px.

Several sources often describe the same bug, so each row merges them.

### 1. Logic (`rabbit.py`)

| Bug | Sources | Found at this layer by | Notes |
| --- | --- | --- | --- |
| Wrong results from n = 71 (float precision) | P1-1, B1, B3 | xfail `test_matches_exact_oracle_above_70[71, 72, 100]` | Every layer above passes the wrong value on unchanged, with status 200. The rounding error in Binet's formula passes 0.5 while the result is still below 2⁵³, so a float could hold the right answer; the calculation misses it. Another symptom of the same bug: results break the recurrence r(n) = r(n−1) + r(n−2) (found by the black-box sweep; it needs no reference value, so it holds whichever offset is intended). |
| The 308-digit result at n = 1473 is a float artefact (12 of 308 digits correct) | B1 | xfail `test_1473_is_exact` | A different bug from n = 71: a float holds about 16 significant digits, so no float result can be exact here, however well it is rounded. `int()` turns the float into an integer whose trailing digits come from its binary form, not from Fibonacci. Fixing the rounding wouldn't fix this; only integer arithmetic would. |
| Off by one: returns F(n+1), so 1, 2, 3, 5, … | P1-2, B2 | xfail `test_rabbit_matches_fibonacci_reference` (approval against F(n) for n = 0 to 100) | The approval test fails for **two** reasons: the offset, from n = 0, and the precision, from n = 71. Its xfail reason names only precision. Whether the offset is a bug is still an open question. |
| Crashes on Python 3.14+ (builtins looked up by position) | Part 2 (Logic) | Conditional xfail `test_runs_on_this_python_version` (xfails only on Python ≥ 3.14) | Can be found at the logic layer by running the script on another Python. The container layer **hides** it by pinning 3.12; it doesn't cause it. |
| Overflow at n = 1474 | Part 2 (Logic), P1-7 | `test_1474_overflows` (passing, documents the behaviour) | The API's limit of 1473 masks it, so above the logic layer it looks like an arbitrary business rule |
| `rabbit.py 0` → 1, `-1` → 0, no argument → 1, extra arguments ignored | Part 2 (Logic) | `test_zero_prints_1`, `test_negative_prints_0`, `test_no_argument_prints_1`, `test_extra_arguments_are_ignored` (passing, document current behaviour) | Masked by the API validation (`n ≥ 1`). Visible only at the logic layer. |

### 2. API (`main.py`, `rabbit_service.py`)

| Bug | Sources | Found at this layer by | Notes |
| --- | --- | --- | --- |
| Two error formats; range errors don't match the published schema; 401, 404 and 405 are undocumented | P1-4, B8, Schemathesis | xfail `test_range_error_body_matches_schema[0, 1474]` and `test_401_is_documented` | Schemathesis found both on its first run, from the schema alone. 404 and 405 aren't covered: the schema has one path and one method, so Schemathesis never requests others. |
| The published schema doesn't state the accepted range: `n` is a plain `integer`, with no `minimum: 1` or `maximum: 1473` | Schemathesis | xfail `test_schema_states_the_accepted_range[0, 1474]` | **New, found by Schemathesis** ("API rejected schema-compliant request"). The limit is written in three places, but not in the one place that clients and generators read. A client built from the schema has no way to know that `1474` will be rejected. Declaring the bounds on the path parameter (FastAPI `Path(ge=1, le=1473)`) would also make FastAPI return range errors in its standard array format, which would fix the string-format part of the row above. |
| Lenient parsing: `1_000` → 1000, `10_0` → 100, `1.0` → 1, `007`, `+5`, whitespace | P1-5, B7 | Not yet | FastAPI/pydantic integer parsing. `input` in the response echoes the reinterpreted value. |
| With duplicate `X-API-Key` headers, the first one wins | B9 | Not yet | Starlette returns the first header. Reproduced against a local server (`aaa, bbb` passes the key check, `bbb, aaa` gets 401), so it doesn't need the hosting layer. |
| When the compute service fails, the public API's 500 response leaks the internal URL and the exception chain: `HTTPConnectionPool(host='rabbit.railway.internal', port=8080): Max retries exceeded with url: /compute/5 (Caused by NameResolutionError(...))` | Mutation, B11 | xfail `test_500_does_not_leak_internal_url` (`TestClient` with the compute service stubbed) | **New, found by mutation testing.** In `main.py`, mutants that changed the `except requests.RequestException` branch, its status code 500 and the upstream `timeout=10` all survived: no test makes the compute service fail. Following that gap up showed `detail=str(exc)`. A 5xx from the compute service leaks its URL the same way (`500 Server Error ... for url: http://rabbit.railway.internal:8080/compute/5`). The black-box run saw no 5xx at all, so it couldn't find this. Later a user saw it in the deployed UI, when the sleeping rabbit service (Hosting) refused the connection: `HTTPConnectionPool(host='rabbit.railway.internal', port=8080): ... [Errno 111] Connection refused`. |

### 3. UI (`rabbit-ui` page)

| Bug | Sources | Found at this layer by | Notes |
| --- | --- | --- | --- |
| The UI shows different numbers than the API: rounded from n = 80, exponent notation from n = 102 | P1-3, B4 | Bombadil `uiShowsApiResultExactly` (fails; for example `1.2605748576272101e+303` for n = 1451). First found by running the page's own JavaScript in Node.js, **without a browser**, then confirmed in Chromium, WebKit and Firefox, which all show identical digits. | The mistake is in the page's code (`res.json()` then `textContent = data.result`); the browser's JavaScript engine only carries it out, the same way in every browser. Measured against the API's own output, the first difference is at **n = 80**, not 78: the API's float values for n = 78 and 79 happen to survive the round trip. Measured against the *correct* values, the UI can't be exact from F(79) > 2⁵³. |
| API key written into the page's JavaScript | P1-6, B5 | Bombadil `apiKeyNotInPage` (fails on the first page load) | A static check of the inline scripts. It can be found without running the page. |
| The page shows the source code (`rabbit.py`) | Part 2 (UI) | Not yet | By design for the exercise, but it gives the answer away |
| `parseInt` truncates silently: `1.9` → 1, `1e3` → 1 | Part 2 (UI), B10 | Bombadil `uiSendsWhatWasTyped` (fails) | Confirmed in Chromium: `1.9` sent 1, `18801.94` sent 18801, `113314701e3` sent 113314701. Values that aren't numbers (`12abc`, `0x1A`, `+5`) never reach the script as a request: the number field empties them, and the page shows its own error. So only decimal and exponent forms are sent as a different number. Not checked in WebKit or Firefox. |
| The page doesn't enforce its own `max="1473"`; larger values reach the API | B10 | Bombadil `outOfRangeShowsError` (holds: the API's 422 message is shown, never a number) | Not harmful today, because the API rejects the value. It is the UI's copy of the limit that nothing checks. |
| Enter starts a second request while the first is still running; the output then shows whichever answer arrives last, which may not match the field | Part 2 (UI) | Reproduced with a Playwright script against the deployed UI: type `10`, press Enter, type `3`, press Enter. In 18 of 40 tries the answers came back in reverse order, and the page showed `89` (the answer for 10) under a field that said `3`. Then reproduced **without a deployment**: Playwright served the page from a local server and answered `/rabbit/10` slower than `/rabbit/3`, and the page showed `89` under `3` every time, in Chromium, WebKit and Firefox. Now strict xfail `test_answers_out_of_order_still_match_the_field` (`tests/test_ui_enter_race.py`), which holds both requests and answers 3 before 10. | The Enter handler calls `runRabbit()` without checking whether a request is running. Only the button is disabled. Nothing ties an answer to the request that asked for it. Against the full local stack the answers always came back in order (0 of 40), so on its own it showed up only on the deployed site, where network jitter reorders them. Controlling the response timing in the test removes that need, so the lowest layer that finds it is the UI. |
| At phone widths (320 and 375 px) the `rabbit.py` panel is clipped and scrolls sideways | Visual | Visual tests at 375 px (mobile screenshots) | The cause is in the page's CSS: a `<pre>` with `overflow-x: auto` and lines wider than the screen. It looks the same in Chromium, WebKit and Firefox, so it belongs to the UI layer, but **it needs a browser to show up**: nothing in the HTML or the script reveals it until the page is laid out. The page itself doesn't scroll sideways. Fits at 768 px and wider. |
| No favicon: the page declares no icon, and `/favicon.ico` returns `404 {"detail":"Not Found"}` | Part 2 (UI) | Not yet. A `TestClient` request for `/favicon.ico` finds it in process, and a static check of the page's `<head>` finds the missing `<link rel="icon">`. | Cosmetic: the browser tab shows a blank default icon, and every page load logs a 404 in the browser console and the server log, which adds noise when looking for real errors. The page's `<head>` has only the charset, viewport and title, and the API has no route for the icon. |
| Accessibility: result and errors not announced (F2), focus lost after pressing the button (F1), contrast (F3, F4), orphan "Output" label (F6), weak focus indicator (F7), range not stated up front (F8), field not marked invalid (F9), no `<main>` landmark (F10) | A11y F1–F4, F6–F10 | axe-core and scripted keyboard checks against the page | All of these are in the page's HTML and CSS (`rabbit_ui()` in `main.py`). The audit ran in Chromium, but none of them are specific to one browser. |

### 4. Browser

| Bug | Sources | Found at this layer by | Notes |
| --- | --- | --- | --- |
| The `type=number` field's up and down arrows differ: Chromium shows them only on hover or focus, WebKit (faintly) and Firefox always | P1-8, Part 2 (Browser), Visual | Visual tests: the Chromium and WebKit baselines differ at the input | Cosmetic, and **the clearest example of a bug that only the browser can show**: the HTML is identical, and each engine draws its own control. The baselines are kept per browser for this reason. Playwright's WebKit is not Safari itself, which the README note is about, so the two may still differ. |
| The scrollable code block can't be reached by keyboard in Safari at narrow widths | A11y F5 | Partly tested. At 375 px, Tab reaches the clipped code block in Chromium and Firefox. In WebKit it doesn't, but Tab doesn't reach the button either | The cause is in the UI (no `tabindex` on `<pre>`), but the failure only shows in browsers that don't make scroll areas focusable themselves. WebKit with default settings stops only at text fields, so the result doesn't separate F5 from that platform default. Still to check: Safari with Option+Tab or with "Press Tab to highlight each item" turned on. |

### 5. Container

| Bug | Sources | Found at this layer by | Notes |
| --- | --- | --- | --- |
| A new Python process per request: slow under load (30 parallel requests take 0.7–2.6 s, against ~300 ms normally) | Part 2 (Container), scratchbook load probe | Not yet | The black-box run measured the symptom. It doesn't need hosting to reproduce. k6 found no new bugs: with two simultaneous users, the deployed API returned the same answers as with one user and was no slower (median ~300 ms). Response time is the same for `n = 1` and `n = 1473`, so starting the process costs more than the calculation does. The slowdown needs more than two users. |
| Both containers run as root: neither Dockerfile has a `USER` instruction, and `id` in either image gives `uid=0(root)` | Container scan | Trivy `trivy config` DS-0002 (HIGH) on both Dockerfiles | **New, found by the container scan.** Nothing breaks, but any flaw that lets a request run code (the app already starts a Python process per request) would run it as root, which makes escaping the container easier. The fix is two lines per Dockerfile: create a user and switch to it. The black-box run can't see this; it only shows from the image or its Dockerfile. |

### 6. Hosting (Railway)

| Bug | Sources | Found at this layer by | Notes |
| --- | --- | --- | --- |
| A trailing slash redirects from HTTPS to **plain HTTP**: `/rabbit/5/` → `307 http://…` | B6 | Only on the deployed URL: locally there's no HTTPS to lose | Found only at hosting, but the fix is probably in the container. uvicorn honours `X-Forwarded-Proto` only from trusted addresses (by default just 127.0.0.1) and otherwise builds `http://` redirects. That mechanism was reproduced locally. That Railway's edge connects from an untrusted address is inferred, not verified. The containers start uvicorn without `--forwarded-allow-ips`. |
| `API_SECRET` not set: the default key `aaa` works | Part 2 (Hosting) | Post-deploy smoke test | Together with the key published in the page (UI), the API key protects nothing |
| The rabbit service stops when idle, and the first request after that fails with a 500 ("Connection refused") | B12 | Railway logs: the container stops 5–10 minutes after its last request and starts on the next one, with no new deployment. A user first saw it in the deployed UI. No test yet. | Likely Railway's Serverless (App Sleeping) setting on the rabbit service; not yet confirmed in the dashboard. The private-network request wakes the container, but arrives before uvicorn listens on 8080, and the API doesn't retry. The second try works. Locally both containers run all the time, so it needs hosting to show up. A smoke test finds it only if it runs after an idle period. The 500 it produces is also how the leaked internal URL (API) reached a real user. |

### Risks, not counted

These are in the layer tables' scope but aren't bugs today, so they aren't counted. Each is worth a check, and one could turn into a bug with a single change.

| Risk | Layer | Sources | Checked by | Why it isn't counted |
| --- | --- | --- | --- | --- |
| Limits `1` and `1473` duplicated in three places (and missing from the schema, see above) | API | Part 2 (API) | `test_boundaries_accepted`, `test_out_of_range_rejected_without_running_script` (compute service) and the API boundary tests in `tests/` | Nothing is wrong yet: all three copies agree. It becomes a bug when one changes. Nothing checks the UI's copy (`max="1473"`). |
| Results up to 308 digits sent as JSON numbers | API | Part 2 (API) | `test_large_integer_result_is_preserved` (passing) | Correct at this layer. It becomes a bug only in clients that parse JSON numbers as floats, which is the UI display bug, already counted under UI. |
| The `api` image must ship `rabbit.py` only so the UI can display it; the copies can drift | Container | Part 2 (Container) | Not yet | The two copies are identical today. |
| pip packages not pinned: each build installs whatever FastAPI, uvicorn and requests versions are newest, and `python:3.12-slim` moves to each new 3.12 patch | Container | Container scan | hadolint DL3013 on both Dockerfiles | The versions installed today work. It becomes a bug when a new release changes behaviour: the image that is deployed can differ from the one that was tested, with no change in git. The Python minor version is pinned, which is what protects the logic from the 3.14 crash; the packages around it aren't. |
| 251 known vulnerabilities in each image (54 HIGH, 0 CRITICAL), 7 HIGH with a fix available (OpenSSL, zstd) | Container | Container scan | `trivy image` on both images | All of them come from the base image: a freshly pulled `python:3.12-slim` has the same 251, and the packages the Dockerfiles add have none. Most are in OS tools the app never runs (`util-linux`, `login`, `ncurses`), and the OpenSSL ones are in QUIC, which nothing here uses. Worth rescanning on every build, because the fixable ones go away on a rebuild after the base image is updated. |
| No `HEALTHCHECK` in either Dockerfile | Container | Container scan | Trivy `trivy config` DS-0026 (LOW) | Railway doesn't use Docker's `HEALTHCHECK`; it has its own health-check setting. Neither would stop the sleeping rabbit service (Hosting) from failing the first request. |
| The compute service has no authentication and relies on the private network | Hosting | Part 2 (Hosting) | Not yet | Nothing reaches it from outside today: the private network does its job. |
| Deploys are manual and not linked to git | Hosting | Part 2 (Hosting) | Not yet | A process risk: it can make what runs differ from git, but it isn't a defect in either. |

### What the mapping shows

- **Most xfails are at the logic layer.** The known-bug tests sit where the most serious bugs are, which matches the testing focus below. But the logic layer has only 6 of the 27 bugs above.
- **The API and UI layers have 14 bugs (22 if each accessibility finding counts separately).** The two schema bugs have known-bug tests (Schemathesis), and Bombadil now fails on four UI bugs: the display mismatch, the published key, `parseInt` truncation and, through the display, the precision bug. Only the clipped code panel needs a browser to find. The Enter race first showed up only on the deployed site, but a UI test that controls the response timing finds it without one. An in-process `TestClient` test and a static check of the page HTML would cover most of them cheaply.
- **Higher layers hide lower-layer bugs.** API validation hides the overflow at 1474 and the odd results for 0, negative numbers and no argument. The pinned container hides the Python 3.14 crash. If a bug is masked from above, the only way to find it is to test the lower layer directly.
- **The display bug is a UI bug, not a browser bug.** It can be found from the page's own code without a browser. A real-browser check still confirms what users see, but it isn't the only place to find the bug.
- **Some bugs only show up in a browser.** The number field's arrows and the clipped code panel have no trace in the HTML or the script. They only appear once an engine draws the page. These are the bugs that justify browser-level tests such as screenshot comparison. They're cosmetic here, which is why the browser layer stays low focus. Even so, "low focus" doesn't mean "no tests": a few screenshots are the only way to see this layer at all.
- **Users meet every bug through hosting, but only three need hosting to be found:** the HTTPS downgrade, the unset secret and the sleeping rabbit service. All three can be checked by a post-deploy smoke test, but the sleeping service only shows up if the test runs after the system has been idle. Few as they are, these are among the most significant bugs for users: the connection can silently drop to plain HTTP, the API key protects nothing, and the first visitor after a quiet spell gets an error.

## Proposed testing focus

### Where to put exploratory testing

1. **Logic, across the whole input range.** Compare results with an exact Fibonacci calculation for every `n` from 1 to 1473. It's cheap (about 40 seconds when run on `rabbit.py` directly; 37 s measured) and it's how the `n = 71` problem is found. Sampling a few values would likely miss it.
2. **UI, with large values.** Compare what the UI shows with what the API returns. The display problem can't be found through the API, only through the UI's own code: by running its script logic, or in a browser.
3. **Runtime variation.** Run `rabbit.py` on other Python versions and operating systems. It shows how fragile the logic is, and why the container matters.

### Where to put automated tests, and what kind

| Test | Layer | Why |
| --- | --- | --- |
| Exact results for all `n` from 1 to 1473 against a reference implementation, run on `rabbit.py` directly | Logic | Catches the precision bug and any regression. It runs fast without the network, so it can run on every change. |
| `rabbit.py` on the Python versions you might upgrade to | Container | Turns "works on my machine" into a known compatibility range before the base image changes. |
| Boundaries `0`, `1`, `1473`, `1474` and one invalid type through the API | API | Keeps the three copies of the limits consistent |
| Missing and wrong key return `401` | API | Cheap, and protects the one security control |
| UI shows exactly the API's digits for a large `n` | UI | The only test that finds the display bug. Running the page's script logic is cheap. Keep one real-browser check to confirm what users see. |
| Screenshots of the page's main states at a desktop and a phone width, per browser engine | Browser | The only kind of test that sees rendering and layout: the clipped code panel and the differing number field. Keep it small, because screenshots are slow and every intended design change means updating the baselines. |
| Container scan (hadolint, `trivy config`, `trivy image`) on every image build | Container | Cheap and static: it finds the root user, the unpinned packages and base-image vulnerabilities without running the app, and a rebuild can change the image even when git doesn't. |
| Post-deploy smoke test: one known value on the deployed URL, run again after the system has been idle | Hosting | Confirms the deployed version works and is wired up correctly. The run after idle catches the first-request failure from the sleeping rabbit service. |

**If only five tests could stay:** the exhaustive logic check, the Python-version check, the API boundaries, the missing-key check, and one UI large-number check.

### What not to test, and why

- **Many small known values through the API.** The original pytest suite (`tests/`) requests `n = 1 … 10` through the network in two parametrised tests, and again in two sequence tests. These tests are slow and can't find any of the important bugs. One known value is enough at the API level.
- **Generated, property-based testing through the API** (Schemathesis) beyond a single run. It is good at finding schema and status-code inconsistencies: on its first run it found the two error formats, the undocumented 401 and the missing range. But it knows nothing about Fibonacci, so it can't tell a wrong number from a right one.
- **Hosting internals.** Railway's networking is the platform's responsibility. Test that the configuration is right, not that the platform works.

## Insight

The original tests point at the layer that's easiest to reach (the API) and at the input range where everything works (`n` up to 10). The serious risks are at the two ends of the stack: the logic, where the numbers go wrong, and the UI, where correct numbers would be displayed wrong. Thinking in layers shows why tests that pass can still leave the most important risks untested.
