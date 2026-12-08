"""Unit tests for rabbit.py — the (obfuscated) CLI that prints rabbit(n).

rabbit.py has no importable functions, so its unit is the script itself:
argv in, stdout/exit code out. It computes rabbit(n) = Fibonacci(n + 1)
(1, 2, 3, 5, 8, ...) via Binet's formula with floats.
"""
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parent.parent / "rabbit.py"


def run(*args):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *map(str, args)],
        capture_output=True, text=True, timeout=10,
    )


def rabbit_oracle(n):
    """Exact integer reference: rabbit(1)=1, rabbit(2)=2, rabbit(n)=rabbit(n-1)+rabbit(n-2)."""
    a, b = 1, 1
    for _ in range(n - 1):
        a, b = b, a + b
    return b


def output(n):
    proc = run(n)
    assert proc.returncode == 0, proc.stderr
    return int(proc.stdout.strip())


# --- Correct behaviour -------------------------------------------------------

@pytest.mark.parametrize("n, expected", [
    (1, 1), (2, 2), (3, 3), (4, 5), (5, 8),
    (6, 13), (7, 21), (8, 34), (9, 55), (10, 89),
])
def test_known_values(n, expected):
    assert output(n) == expected


@pytest.mark.parametrize("n", [20, 40, 60, 69, 70])
def test_matches_exact_oracle_up_to_70(n):
    assert output(n) == rabbit_oracle(n)


def test_output_is_single_integer_line():
    proc = run(5)
    assert proc.stdout == "8\n"
    assert proc.stderr == ""


def test_upper_service_bound_1473_produces_a_number():
    proc = run(1473)
    assert proc.returncode == 0
    assert proc.stdout.strip().isdigit()


# --- Edge cases: documents current behaviour ---------------------------------

def test_no_argument_prints_1():
    assert run().stdout.strip() == "1"


def test_zero_prints_1():
    assert output(0) == 1


def test_negative_prints_0():
    assert output(-1) == 0


def test_extra_arguments_are_ignored():
    assert output(5) == int(run(5, 6).stdout.strip())


@pytest.mark.parametrize("bad", ["abc", "1.5", "1 2", ""])
def test_non_integer_input_fails_with_valueerror(bad):
    proc = run(bad)
    assert proc.returncode != 0
    assert "ValueError" in proc.stderr


def test_1474_overflows():
    proc = run(1474)
    assert proc.returncode != 0
    assert "OverflowError" in proc.stderr


# --- Known bugs (strict xfail: will alert when fixed) ------------------------

@pytest.mark.xfail(strict=True, reason="BUG: float precision in Binet's formula; wrong from n=71")
@pytest.mark.parametrize("n", [71, 72, 100])
def test_matches_exact_oracle_above_70(n):
    assert output(n) == rabbit_oracle(n)


@pytest.mark.xfail(strict=True, reason="BUG: n=1473 result is a float artefact, not the exact value")
def test_1473_is_exact():
    assert output(1473) == rabbit_oracle(1473)


@pytest.mark.xfail(
    sys.version_info >= (3, 14), strict=True,
    reason="BUG: crashes on Python 3.14+ (AttributeError: 'str' object has no attribute '__dict__')",
)
def test_runs_on_this_python_version():
    proc = run(5)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "8"
