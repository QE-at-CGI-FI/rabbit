"""Visual regression tests for /rabbit-ui.

Each test drives the page into a state, takes a full-page screenshot and
compares it with a baseline image in tests/ui-snapshots/.

Rendering differs between browsers and operating systems (fonts, form
controls such as the number input's spinner), so baselines are kept per
browser and platform, e.g. `result-desktop-chromium-darwin.png`.

    pytest tests/test_ui_visual.py                              # Chromium
    pytest tests/test_ui_visual.py --browser webkit             # Safari engine
    UPDATE_SNAPSHOTS=1 pytest tests/test_ui_visual.py           # accept changes

A missing baseline is written and the test fails once, so a new baseline is
always looked at before it is trusted. On a mismatch, the actual screenshot
and a diff image are written to tests/ui-snapshots/__diff__/.
"""
import os
import sys
from pathlib import Path

import pytest

pytest.importorskip("playwright")
from PIL import Image, ImageChops  # noqa: E402
from playwright.sync_api import Page, expect  # noqa: E402

from conftest import BASE_URL  # noqa: E402

SNAPSHOT_DIR = Path(__file__).parent / "ui-snapshots"
DIFF_DIR = SNAPSHOT_DIR / "__diff__"
UPDATE = os.environ.get("UPDATE_SNAPSHOTS") == "1"

# A pixel counts as changed when any channel differs by more than this (0-255).
PIXEL_THRESHOLD = 25
# The test fails when more than this share of pixels changed.
MAX_DIFF_RATIO = 0.001

VIEWPORTS = {
    "desktop": {"width": 1280, "height": 800},
    "mobile": {"width": 375, "height": 812},
}


def assert_matches_snapshot(page: Page, name: str, browser_name: str) -> None:
    filename = f"{name}-{browser_name}-{sys.platform}.png"
    baseline = SNAPSHOT_DIR / filename
    actual_bytes = page.screenshot(full_page=True, animations="disabled", caret="hide")

    if UPDATE or not baseline.exists():
        SNAPSHOT_DIR.mkdir(exist_ok=True)
        baseline.write_bytes(actual_bytes)
        if not UPDATE:
            pytest.fail(f"No baseline existed; wrote {baseline}. Review it, then re-run.")
        return

    DIFF_DIR.mkdir(exist_ok=True)
    actual_path = DIFF_DIR / filename.replace(".png", ".actual.png")
    actual_path.write_bytes(actual_bytes)

    expected = Image.open(baseline).convert("RGB")
    actual = Image.open(actual_path).convert("RGB")
    if expected.size != actual.size:
        pytest.fail(f"{filename}: size changed from {expected.size} to {actual.size}; see {actual_path}")

    diff = ImageChops.difference(expected, actual)
    mask = diff.convert("L").point(lambda v: 255 if v > PIXEL_THRESHOLD else 0)
    changed = mask.histogram()[255]
    ratio = changed / (expected.width * expected.height)
    if ratio > MAX_DIFF_RATIO:
        highlight = Image.new("RGB", expected.size, (255, 0, 255))
        Image.composite(highlight, expected.point(lambda v: v // 3), mask).save(
            DIFF_DIR / filename.replace(".png", ".diff.png")
        )
        pytest.fail(f"{filename}: {changed} pixels ({ratio:.3%}) differ; see {DIFF_DIR}")

    actual_path.unlink()


@pytest.fixture(params=VIEWPORTS, ids=list(VIEWPORTS))
def ui(page: Page, request):
    page.set_viewport_size(VIEWPORTS[request.param])
    page.goto(f"{BASE_URL}/rabbit-ui")
    expect(page.locator("#run-btn")).to_be_visible()
    page.viewport_name = request.param
    return page


def ask(page: Page, value: str) -> None:
    page.fill("#n-input", value)
    page.click("#run-btn")
    expect(page.locator("#run-btn")).to_have_text("Ask the rabbit")


def test_initial(ui, browser_name):
    assert_matches_snapshot(ui, f"initial-{ui.viewport_name}", browser_name)


def test_result(ui, browser_name):
    ask(ui, "8")
    expect(ui.locator("#output")).to_have_text("34")
    assert_matches_snapshot(ui, f"result-{ui.viewport_name}", browser_name)


def test_client_error(ui, browser_name):
    ask(ui, "0")
    expect(ui.locator("#output")).to_have_text("Please enter a positive integer.")
    assert_matches_snapshot(ui, f"client-error-{ui.viewport_name}", browser_name)


def test_server_error(ui, browser_name):
    ask(ui, "1474")
    expect(ui.locator("#output")).to_contain_text("too large")
    assert_matches_snapshot(ui, f"server-error-{ui.viewport_name}", browser_name)
