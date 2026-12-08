"""Unit tests for rabbit_service.py (FastAPI app, in-process via TestClient).

subprocess.run is stubbed so these tests isolate the service's own logic:
range validation, subprocess invocation, and error/result mapping.
"""
import subprocess
import sys
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

import rabbit_service


@pytest.fixture
def client():
    return TestClient(rabbit_service.app, raise_server_exceptions=False)


@pytest.fixture
def fake_run(monkeypatch):
    """Replace subprocess.run; tests set .result and inspect .calls."""
    state = SimpleNamespace(calls=[], result=SimpleNamespace(returncode=0, stdout="8\n", stderr=""))

    def _run(cmd, **kwargs):
        state.calls.append((cmd, kwargs))
        return state.result

    monkeypatch.setattr(rabbit_service.subprocess, "run", _run)
    return state


# --- Happy path --------------------------------------------------------------

def test_returns_result_from_script_stdout(client, fake_run):
    r = client.get("/compute/5")
    assert r.status_code == 200
    assert r.json() == {"result": 8}


def test_invokes_rabbit_script_with_n(client, fake_run):
    client.get("/compute/42")
    (cmd, kwargs), = fake_run.calls
    assert cmd == [sys.executable, str(rabbit_service._RABBIT_SCRIPT), "42"]
    assert kwargs == {"capture_output": True, "text": True, "timeout": 10}


def test_script_path_points_to_existing_rabbit_py():
    assert rabbit_service._RABBIT_SCRIPT.name == "rabbit.py"
    assert rabbit_service._RABBIT_SCRIPT.is_file()


def test_stdout_whitespace_is_stripped(client, fake_run):
    fake_run.result.stdout = "  13 \n"
    assert client.get("/compute/6").json() == {"result": 13}


def test_large_integer_result_is_preserved(client, fake_run):
    big = 10**300 + 7
    fake_run.result.stdout = f"{big}\n"
    assert client.get("/compute/1473").json()["result"] == big


# --- Range validation --------------------------------------------------------

@pytest.mark.parametrize("n", [1, 1473])
def test_boundaries_accepted(client, fake_run, n):
    assert client.get(f"/compute/{n}").status_code == 200


@pytest.mark.parametrize("n", [0, -1, 1474, 10**6])
def test_out_of_range_rejected_without_running_script(client, fake_run, n):
    r = client.get(f"/compute/{n}")
    assert r.status_code == 422
    assert r.json()["detail"] == "n out of range (1–1473)."
    assert fake_run.calls == []


@pytest.mark.parametrize("n", ["abc", "1.5", "%20"])
def test_non_integer_path_rejected_by_fastapi(client, fake_run, n):
    assert client.get(f"/compute/{n}").status_code == 422
    assert fake_run.calls == []


# --- Error mapping -----------------------------------------------------------

def test_nonzero_exit_maps_to_500_with_stderr(client, fake_run):
    fake_run.result = SimpleNamespace(returncode=1, stdout="", stderr="  boom\n")
    r = client.get("/compute/5")
    assert r.status_code == 500
    assert r.json() == {"detail": "boom"}


def test_script_killed_by_signal_maps_to_500_with_stderr(client, fake_run):
    # A process killed by a signal (OOM killer, SIGKILL) has a negative return code.
    fake_run.result = SimpleNamespace(returncode=-9, stdout="", stderr="Killed\n")
    r = client.get("/compute/5")
    assert r.status_code == 500
    assert r.json() == {"detail": "Killed"}


def test_non_numeric_stdout_gives_500(client, fake_run):
    fake_run.result.stdout = "not a number"
    assert client.get("/compute/5").status_code == 500


def test_timeout_gives_500(client, monkeypatch):
    def _timeout(cmd, **kw):
        raise subprocess.TimeoutExpired(cmd, kw["timeout"])
    monkeypatch.setattr(rabbit_service.subprocess, "run", _timeout)
    assert client.get("/compute/5").status_code == 500


# --- Docs disabled (internal service) ----------------------------------------

@pytest.mark.parametrize("path", ["/docs", "/redoc"])
def test_docs_endpoints_disabled(client, path):
    assert client.get(path).status_code == 404


# --- Integration seam: real script, no stub ----------------------------------

@pytest.mark.parametrize("n, expected", [(1, 1), (10, 89), (70, 308061521170129)])
def test_end_to_end_with_real_script(client, n, expected):
    assert client.get(f"/compute/{n}").json() == {"result": expected}
