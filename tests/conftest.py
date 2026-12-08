"""Shared fixtures: starts local test servers unless BASE_URL is set.

Locally this starts both layers: the compute service (rabbit_service.py) on a
free port, and the public API (main.py) pointed at it.
"""
import os
import socket
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlparse

import pytest
import requests

PROJECT_ROOT = Path(__file__).parent.parent
BASE_URL = os.environ.get("BASE_URL", "http://localhost:8001")
_MANAGED = BASE_URL.startswith(("http://localhost", "http://127.0.0.1"))


def _free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _start(app, port, env=None):
    return subprocess.Popen(
        [sys.executable, "-m", "uvicorn", app, "--host", "127.0.0.1", "--port", str(port)],
        cwd=PROJECT_ROOT,
        env=env,
    )


def _wait_until_up(proc, url, name):
    for _ in range(30):
        if proc.poll() is not None:
            raise RuntimeError(f"{name} exited with code {proc.returncode}; see output above.")
        try:
            requests.get(url, timeout=1)
            return
        except requests.ConnectionError:
            time.sleep(0.3)
    raise RuntimeError(f"{name} did not start in time.")


def _stop(procs):
    for proc in procs:
        proc.terminate()
    for proc in procs:
        proc.wait()


@pytest.fixture(scope="session", autouse=True)
def server():
    """Start the compute service and the API locally; skip when BASE_URL points elsewhere."""
    if not _MANAGED:
        yield
        return

    compute_url = f"http://127.0.0.1:{_free_port()}"
    api_port = urlparse(BASE_URL).port or 80
    procs = []
    try:
        procs.append(_start("rabbit_service:app", urlparse(compute_url).port))
        _wait_until_up(procs[-1], f"{compute_url}/compute/1", "Compute service")

        procs.append(_start("main:app", api_port, env={**os.environ, "RABBIT_SERVICE_URL": compute_url}))
        _wait_until_up(procs[-1], f"{BASE_URL}/rabbit/1", "API server")
    except Exception:
        _stop(procs)
        raise

    yield

    _stop(procs)
