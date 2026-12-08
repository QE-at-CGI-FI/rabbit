"""Unit tests for main.py (public API, in-process via TestClient).

requests.get is stubbed, so the compute service never runs. That makes its
failures easy to produce, which the HTTP tests in tests/ can't do. These tests
were written to kill the mutants that survived `mutation/run.sh main`.
"""
from types import SimpleNamespace

import pytest
import requests
from fastapi.testclient import TestClient

import main

AUTH = {"X-API-Key": "aaa"}


@pytest.fixture
def client():
    return TestClient(main.app, raise_server_exceptions=False)


@pytest.fixture
def fake_get(monkeypatch):
    """Replace requests.get in main; tests set .response or .error and inspect .calls."""
    state = SimpleNamespace(calls=[], error=None, response=None)

    def _get(url, **kwargs):
        state.calls.append((url, kwargs))
        if state.error:
            raise state.error
        if state.response is not None:
            return state.response
        resp = requests.Response()
        resp.status_code = 200
        resp._content = b'{"result": 8}'
        return resp

    monkeypatch.setattr(main.requests, "get", _get)
    return state


# --- Happy path --------------------------------------------------------------

def test_forwards_to_compute_service_with_timeout(client, fake_get):
    r = client.get("/rabbit/5", headers=AUTH)
    assert r.json() == {"input": 5, "result": 8}
    (url, kwargs), = fake_get.calls
    assert url == f"{main._RABBIT_SERVICE_URL}/compute/5"
    assert kwargs == {"timeout": 10}


# --- Range validation --------------------------------------------------------

@pytest.mark.parametrize("n", [1, 1473])
def test_boundaries_are_forwarded(client, fake_get, n):
    assert client.get(f"/rabbit/{n}", headers=AUTH).status_code == 200
    assert len(fake_get.calls) == 1


@pytest.mark.parametrize("n, detail", [
    (0, "n must be a positive integer."),
    (-1, "n must be a positive integer."),
    (1474, "n is too large; maximum supported value is 1473."),
])
def test_out_of_range_rejected_without_calling_compute(client, fake_get, n, detail):
    r = client.get(f"/rabbit/{n}", headers=AUTH)
    assert r.status_code == 422
    assert r.json() == {"detail": detail}
    assert fake_get.calls == []


# --- Authentication ----------------------------------------------------------

@pytest.mark.parametrize("headers", [{}, {"X-API-Key": "wrong"}])
def test_missing_or_wrong_key_gets_own_401_message(client, fake_get, headers):
    r = client.get("/rabbit/5", headers=headers)
    assert r.status_code == 401
    assert r.json() == {"detail": "Invalid or missing API key."}
    assert fake_get.calls == []


# --- Compute service failures ------------------------------------------------

def test_unreachable_compute_service_gives_json_500(client, fake_get):
    fake_get.error = requests.ConnectionError("connection refused")
    r = client.get("/rabbit/5", headers=AUTH)
    assert r.status_code == 500
    assert "detail" in r.json()


def test_compute_service_5xx_gives_json_500(client, fake_get):
    resp = requests.Response()
    resp.status_code = 500
    resp.reason = "Internal Server Error"
    resp.url = f"{main._RABBIT_SERVICE_URL}/compute/5"
    fake_get.response = resp
    r = client.get("/rabbit/5", headers=AUTH)
    assert r.status_code == 500
    assert "detail" in r.json()


# Known bug (strict xfail: will alert when fixed)
@pytest.mark.xfail(strict=True, reason="BUG: the 500 detail is str(exc), which leaks the internal compute URL")
def test_500_does_not_leak_internal_url(client, fake_get):
    fake_get.error = requests.ConnectionError(
        "HTTPConnectionPool(host='rabbit.railway.internal', port=8080): "
        "Max retries exceeded with url: /compute/5"
    )
    r = client.get("/rabbit/5", headers=AUTH)
    assert "rabbit.railway.internal" not in r.text
    assert "/compute/" not in r.text


# --- UI route ----------------------------------------------------------------

def test_ui_is_served_as_html_with_the_script(client):
    r = client.get("/rabbit-ui")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/html")
    assert main._RABBIT_SCRIPT.read_text().splitlines()[0] in r.text


def test_ui_is_left_out_of_the_api_schema(client):
    assert "/rabbit-ui" not in client.get("/openapi.json").json()["paths"]
