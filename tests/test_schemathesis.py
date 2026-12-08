"""Property-based tests generated from the API's own OpenAPI schema (Schemathesis).

Schemathesis reads /openapi.json from the running API, generates requests for
every operation, and checks each response: no 5xx, documented status codes and
content types, response bodies that match the schema, and that requests without
a valid key are rejected.

Three of those checks fail today on known defects, so each of them is a
separate test, pinned to one concrete request and marked xfail(strict=True):
- 401 is returned but not documented.
- Range errors (n < 1, n > 1473) return `detail` as a string. The schema says
  it is an array of {loc, msg, type}.
- The schema allows any integer, but n > 1473 is rejected.
While a defect is there, its test shows as xfail. When it is fixed, the test
reports XPASS and fails, so the marker can't outlive the bug. The generated
test runs every other check, so these known defects can't hide a new one.

The schema is fetched from the server under test, so this uses the same BASE_URL
as the other tests:

    pytest tests/test_schemathesis.py                         # local, auto-starts the servers
    BASE_URL=https://... pytest tests/test_schemathesis.py    # deployed
"""
import pytest
import schemathesis
from hypothesis import settings
from schemathesis.specs.openapi.checks import (
    positive_data_acceptance,
    response_schema_conformance,
    status_code_conformance,
)

from conftest import BASE_URL

AUTH = {"X-API-Key": "aaa"}
KNOWN_DEFECT_CHECKS = [status_code_conformance, response_schema_conformance, positive_data_acceptance]


@pytest.fixture(scope="session")
def api_schema(server):
    # Loaded in a fixture, not at import time, so the local servers are up first.
    return schemathesis.openapi.from_url(f"{BASE_URL}/openapi.json")


schema = schemathesis.pytest.from_fixture("api_schema")


@schema.parametrize()
@settings(max_examples=100, deadline=None)
def test_api_conforms_to_its_schema(case):
    case.call_and_validate(headers=AUTH, excluded_checks=KNOWN_DEFECT_CHECKS)


def _rabbit_case(api_schema, n):
    return api_schema["/rabbit/{n}"]["GET"].Case(path_parameters={"n": n})


@pytest.mark.xfail(strict=True, reason="Known defect: 401 is not listed in the OpenAPI responses.")
def test_401_is_documented(api_schema):
    _rabbit_case(api_schema, 1).call_and_validate(checks=[status_code_conformance])


@pytest.mark.xfail(strict=True, reason="Known defect: range errors return detail as a string, not the documented array.")
@pytest.mark.parametrize("n", [0, 1474])
def test_range_error_body_matches_schema(api_schema, n):
    _rabbit_case(api_schema, n).call_and_validate(headers=AUTH, checks=[response_schema_conformance])


@pytest.mark.xfail(strict=True, reason="Known defect: the schema allows any integer, but only 1..1473 is accepted.")
@pytest.mark.parametrize("n, bound", [(0, "minimum"), (1474, "maximum")])
def test_schema_states_the_accepted_range(api_schema, n, bound):
    # positive_data_acceptance only judges requests Schemathesis generated itself,
    # so this compares the schema and the response directly. Either fix passes:
    # the schema states the bound, or the API accepts the value.
    n_schema = api_schema.raw_schema["paths"]["/rabbit/{n}"]["get"]["parameters"][0]["schema"]
    response = _rabbit_case(api_schema, n).call(headers=AUTH)
    assert bound in n_schema or response.status_code == 200, (
        f"Schema {n_schema} allows n={n}, but the API answered {response.status_code}: {response.text}"
    )
