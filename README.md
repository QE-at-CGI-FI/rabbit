# rabbit

An exploratory API testing exercise. You get information through reference (someone writes authoritatively), inference (you discover patterns), or conference (someone tells you). Here you don't have reference — turn up inference to test this!

## Deployment

Deployed to Railway: two containers, one project

UI: 0

API: https://api-production-d3790.up.railway.app (requires secret)

Docs: https://api-production-d3790.up.railway.app/docs

The rabbit service runs internally on rabbit.railway.internal:8080 — not exposed to the internet. The api service is the only public endpoint. Cross-service communication goes over Railway's private network.

To redeploy from the current directory (deployment is not linked to GitHub):

```bash
railway up --service rabbit --detach
railway up --service api --detach
```

## Run with Docker (recommended)

Requires Docker with Compose.

```bash
docker compose up --build
```

Two containers start: `rabbit` (compute service, internal) and `api` (API + UI, port 8000).

- API: http://localhost:8000/rabbit/{n} — `n` must be a positive integer ≤ 1473 (larger values overflow)
- UI: http://localhost:8000/rabbit-ui
- Docs: http://localhost:8000/docs

## Run locally

Requires Python 3.12+.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Start the compute service in one terminal:

```bash
uvicorn rabbit_service:app --port 8080
```

Start the API in another:

```bash
RABBIT_SERVICE_URL=http://localhost:8080 uvicorn main:app --reload
```

## Test

All test tools support running against local or deployed targets.

**pytest**

```bash
# local (auto-starts a server)
pytest tests/

# deployed
BASE_URL=https://api-production-d3790.up.railway.app pytest tests/
```

**Visual tests (UI)**

`tests/test_ui_visual.py` takes full-page screenshots of `/rabbit-ui` in four states (initial, result, client error, server error) at desktop and mobile widths. It compares each screenshot with a baseline in `tests/ui-snapshots/`. Browsers and operating systems render fonts and form controls differently, so each browser and platform has its own baselines.

```bash
playwright install chromium webkit                                  # once
pytest tests/test_ui_visual.py                                      # Chromium
pytest tests/test_ui_visual.py --browser chromium --browser webkit  # also the Safari engine
UPDATE_SNAPSHOTS=1 pytest tests/test_ui_visual.py                   # accept an intended change
```

When a screenshot doesn't match, the test writes the actual image and a diff (changed pixels in magenta) to `tests/ui-snapshots/__diff__/`.

**Enter race test (UI)**

`tests/test_ui_enter_race.py` types `10`, presses Enter, then types `3` and presses Enter while the first request is still running. It holds both `/rabbit/{n}` requests and answers them in an order it chooses, so it needs no deployment and no timing. Answering in order passes. Answering `3` before `10` is a strict `xfail`: the page shows `89` under a field that says `3`.

```bash
pytest tests/test_ui_enter_race.py -rxX --browser chromium --browser webkit --browser firefox
```

**Unit tests across Python versions (tox)**

`tox.ini` runs `unit-tests/` on Python 3.10–3.14 and skips any version that isn't installed. With `tox-uv`, any missing interpreters are downloaded for you:

```bash
uv tool run --with tox-uv tox            # all versions
uv tool run --with tox-uv tox -e py312   # one version
```

**Bruno**

Open the `bruno/` folder as a collection in the Bruno app. Select the `local` or `deployed` environment from the environment switcher, then run the requests in the `rabbit/` folder.

Or from the command line (CLI 4.x is needed — older versions can't parse the `settings` blocks the app writes):

```bash
cd bruno
npx @usebruno/cli@4.3.0 run rabbit --env deployed   # or --env local
```

**k6 (timing and two simultaneous users)**

`k6/rabbit.js` is not a load test. First, one user asks for n = 1, 8, 70, 71, 500 and 1473 a few times, which gives a latency baseline for each n. Then two users ask at the same time for 20 s. Every answer must match the answer the API gave when one user asked alone, and the summary lists the solo and two-user latency for each n side by side. The latency thresholds are placeholders, because the API states no latency budget.

```bash
k6 run k6/rabbit.js                                               # local, http://localhost:8000
k6 run -e BASE_URL=https://api-production-d3790.up.railway.app -e API_KEY=<secret> k6/rabbit.js
k6 run -e TWO_USER_DURATION=60s -e SOLO_ROUNDS=10 k6/rabbit.js    # longer run
```

**REST Client**

Open `rest-client/read.http` in VS Code with the REST Client extension installed. Uncomment the `@baseUrl` line for your target, then send requests with `Send Request`.

**Schemathesis**

`tests/test_schemathesis.py` generates requests from the API's own `/openapi.json` and checks each response against the schema: no 5xx, documented status codes and content types, and that requests without a key are rejected. It uses the same `BASE_URL` as the other pytest tests:

```bash
pytest tests/test_schemathesis.py -rxX                                                  # local
BASE_URL=https://api-production-d3790.up.railway.app pytest tests/test_schemathesis.py -rxX   # deployed
```

Three known defects show as `xfail`: 401 is not documented, range errors return `detail` as a string instead of the documented array, and the schema doesn't state that only 1..1473 is accepted. Each one has its own test, so it can't hide other failures. When one of them is fixed, its test reports XPASS and fails, as a reminder to remove the marker.

Or run the Schemathesis CLI directly:
`uvx schemathesis run http://localhost:8000/openapi.json --header "X-API-Key: aaa"`

If you installed schemathesis
`st run http://localhost:8000/openapi.json --header "X-API-Key: aaa" --report=junit`

**Bombadil (property-based UI testing)**

`bombadil/spec.ts` drives `/rabbit-ui` in headless Chrome with [Bombadil](https://github.com/antithesishq/bombadil). It types values into the field (mostly valid n, plus boundaries and forms like `1.9`, `1e3`, `12abc`), clears the field, clicks the button, presses Enter and reloads, in random order. After every step it checks the UI properties from `scratchbook/property-catalog.md`. To get the oracle, the spec wraps the page's `fetch` and records the raw API response, which keeps every digit of `result`.

| Property | Scratchbook slug | Today |
| --- | --- | --- |
| `uiShowsApiResultExactly` | `ui-shows-api-result-exactly` | fails from n = 80 |
| `uiShowsExactFibonacci` | `result-is-exact-fib-n-plus-1` | fails from n = 71 |
| `uiSendsWhatWasTyped` | `ui-input-domain-matches-api` | fails: `1.9` sends 1, `5e3` sends 5 |
| `apiKeyNotInPage` | `api-key-not-published-to-clients` | fails on the first page load |
| `inRangeGetsIntegerResult` | `valid-range-returns-integer-result` | holds |
| `outOfRangeShowsError` | `out-of-range-rejected-with-422` | holds |
| `noServerErrors` | `no-client-input-causes-5xx` | holds |
| `requestEventuallyCompletes` | `service-recovers-after-burst` | holds (15 s bound) |

It also includes Bombadil's default properties, except `noHttpErrorCodes`, because the UI gets a 422 by design for n above 1473.

```bash
cd bombadil
npm install                                                         # once; installs the Bombadil CLI
npm test                                                            # local, http://localhost:8000, 2 minutes
BASE_URL=https://api-production-d3790.up.railway.app npm test       # deployed
TIME_LIMIT=10m npm test                                             # longer run
npm run inspect                                                     # browse the last trace
```

The services must already be running (see "Run locally" or Docker). The run exits with code 2 while the known defects remain. The CLI prints a `--reproduce` command to replay the run.

**Mutation testing (cosmic-ray)**

Mutation testing makes small changes to the code (`!=` to `>`, `1473` to `1474`, `+` to `-`) and checks that some test fails for each change. A mutant that survives points to behaviour no test pins down.

cosmic-ray is used instead of mutmut. mutmut skips decorated functions, which covers every FastAPI endpoint, and it never mutates module-level code, which is all of `rabbit.py`. cosmic-ray edits files in place, so `mutation/run.sh` runs each target on a temporary copy of the repo and leaves your checkout untouched.

```bash
pip install cosmic-ray
mutation/run.sh                    # all targets: rabbit_service, main, rabbit
mutation/run.sh rabbit_service     # one target (configs in mutation/*.toml)
```

| Target | Tests used | Mutants | Run time |
| --- | --- | --- | --- |
| `rabbit_service.py` | `unit-tests/` | 44 | ~3 min |
| `main.py` | `unit-tests/` (`test_main.py` stubs the compute service) | 50 | ~1.5 min |
| `rabbit.py` | `unit-tests/` | 544 | ~30 min |

Current survivors: none in `main.py` or `rabbit_service.py`. Eleven in `rabbit.py`, all equivalent (same output for every input tried). The obfuscation computes indexes and lengths in ways that tolerate small changes. For example, `zip()` drops a list's extra copies, `78 + 1`, `78 | 1` and `78 ^ 1` are all 79, and `len(argv) > 1` equals `!= 1`.

Reports are written to `mutation/reports/<target>.txt`, with an HTML version alongside that is not committed. Each report lists every mutant with its outcome; search for `SURVIVED`. The copy includes files you haven't committed yet, so new tests count right away.

**Container checks (hadolint, Trivy)**

These check how well and how securely the images are built, not what the code computes. hadolint lints the Dockerfiles. `trivy config` checks them for security misconfigurations, and `trivy image` scans the built images for known vulnerabilities (Debian packages and Python packages) and secrets.

```bash
brew install hadolint trivy
container-scan/run.sh              # builds both images, writes container-scan/reports/
```

| Check | `Dockerfile` (api) | `Dockerfile.rabbit` |
| --- | --- | --- |
| hadolint | DL3013: pip versions not pinned | Same |
| trivy config | DS-0002 (HIGH): no `USER`, runs as root. DS-0026 (LOW): no `HEALTHCHECK` | Same |
| trivy image | 251 known vulnerabilities (54 HIGH, 0 CRITICAL), 7 HIGH with a fix available. No secrets | Same |

Every vulnerability comes from the base image: a freshly pulled `python:3.12-slim` has exactly the same 251. The packages the Dockerfiles install (FastAPI, uvicorn, requests and their dependencies) have none. The 7 fixable HIGH are in OpenSSL and zstd, and a rebuild after the base image is updated, or an `apt-get upgrade` in the Dockerfile, removes them. Reports are written to `container-scan/reports/`; the full image scans are not committed, the `-fixable` versions are.

# Bugs and insights

- If you run rabbit.py natively on windows, it fails. It does not fail when dockerized to run in this deployment. Do you understand why?

- You could say the application has off by one error. But the main requirement driving this app is the shape of the code. Would there be a way to preserve the shape and address the off by one error?

- In Chrome, the text field to enter values shows up/down arrows to change the value that aren't shown in Safari. Does this matter?

- The UI in 100% does not fix screen of size that feels relevant. Font choice could change, but should it?

- What risks would you attribute the the architectural layers? Did you end up naming 1) logic 2) API 3) UI 4) Browser 5) Container 6) Hosting? Knowing this, would you target your automated tests to leave behind differently?

## Possible, even recommended tools

Sending requests, looking at responses

- curl
- swagger (the UI for openAPI documentation)
- scalar (the replacement for swagger https://scalar.com/guides/migration/swagger-ui)
- rest client

Sending requests, asserting on responses

- bruno (\*git-first approach)
- postman / insomnia (\*ui first approach)
- soapUI (\*ui first approach)
- programming-language native e.g python - pytest - requests or typescript - playwright (git-only approach)

Default-all asserting for responses

- approvals (library for multiple programming languages)

Generative, with packaged asserts (properties)

- schemathesis
- restler https://github.com/microsoft/restler-fuzzer
- evomaster https://github.com/WebFuzzing/evomaster

Setting up scope of testing by mocking

- wiremock
