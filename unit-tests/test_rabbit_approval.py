"""Combination approval test for rabbit.py.

Runs the script for every n in 0..100 and approves the "n<TAB>output" lines
against local_ref.txt (the Fibonacci reference table F(n)) in this folder.
On mismatch, approvaltests writes local_ref.received.txt next to it and prints
a diff; compare the two files to see where the rabbit disagrees.
"""
import subprocess
import sys
from pathlib import Path

import pytest
from approvaltests import Options
from approvaltests.combination_approvals import verify_all_combinations
from approvaltests.core.namer import Namer
from approvaltests.reporters import PythonNativeReporter

HERE = Path(__file__).parent
SCRIPT = HERE.parent / "rabbit.py"


class LocalRefNamer(Namer):
    """Use local_ref.txt as the approved file instead of the default naming."""

    def get_approved_file(self, extension_with_dot: str) -> str:
        return str(HERE / "local_ref.txt")

    def get_received_file(self, extension_with_dot: str) -> str:
        return str(HERE / "local_ref.received.txt")


def rabbit(n):
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), str(n)],
        capture_output=True, text=True, timeout=10,
    )
    if proc.returncode != 0:
        return f"ERROR: {proc.stderr.strip().splitlines()[-1]}"
    return proc.stdout.strip()


# Known bug (strict xfail: will alert when fixed)
@pytest.mark.xfail(strict=True, reason="BUG: returns F(n+1), not F(n), from n=0; and float precision in Binet's formula, wrong from n=71")
def test_rabbit_matches_fibonacci_reference():
    verify_all_combinations(
        rabbit,
        [range(0, 101)],
        formatter=lambda args, result: f"{args[0]}\t{result}\n",
        options=Options()
        .with_namer(LocalRefNamer())
        .with_reporter(PythonNativeReporter()),
    )
