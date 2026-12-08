"""The Enter race in /rabbit-ui: the output can answer an earlier question.

Pressing Enter calls runRabbit() even while a request is running (only the
button is disabled), and the page shows whichever answer arrives last. If the
answers come back out of order, the output no longer matches the field.

The test holds each /rabbit/{n} request and answers them in the order it
chooses, so it needs no deployment and no timing: the race is a UI bug, and
this is the UI layer finding it. The page itself comes from BASE_URL, so it
runs the same against the local server and the deployed one.

    pytest tests/test_ui_enter_race.py -rxX
    pytest tests/test_ui_enter_race.py -rxX --browser chromium --browser webkit --browser firefox
"""
import json

import pytest

pytest.importorskip("playwright")
from playwright.sync_api import Page, Route, expect  # noqa: E402

from conftest import BASE_URL  # noqa: E402

RESULTS = {10: 89, 3: 3}


class HeldRequests:
    """Intercepts /rabbit/{n} and keeps each request until the test answers it."""

    def __init__(self, page: Page):
        self.page = page
        self.routes: dict[int, Route] = {}
        page.route("**/rabbit/*", self._hold)

    def _hold(self, route: Route) -> None:
        self.routes[int(route.request.url.rsplit("/", 1)[1])] = route

    def wait_for(self, n: int) -> None:
        for _ in range(200):
            if n in self.routes:
                return
            self.page.wait_for_timeout(10)
        pytest.fail(f"The page never requested /rabbit/{n}")

    def answer(self, n: int) -> None:
        self.routes[n].fulfill(
            status=200,
            content_type="application/json",
            body=json.dumps({"input": n, "result": RESULTS[n]}),
        )


def ask_10_then_3(page: Page) -> HeldRequests:
    """Type 10 and press Enter, then type 3 and press Enter while 10 is still running."""
    held = HeldRequests(page)
    page.goto(f"{BASE_URL}/rabbit-ui")
    field = page.locator("#n-input")
    field.fill("10")
    field.press("Enter")
    held.wait_for(10)
    field.fill("3")
    field.press("Enter")
    held.wait_for(3)
    return held


def test_answers_in_order_match_the_field(page: Page):
    """Control: when the answers arrive in the order asked, the output matches the field."""
    held = ask_10_then_3(page)
    held.answer(10)
    held.answer(3)
    expect(page.locator("#output")).to_have_text("3")
    expect(page.locator("#n-input")).to_have_value("3")


@pytest.mark.xfail(
    strict=True,
    reason="Known bug: Enter starts a second request while one is running, and the last answer to arrive wins",
)
def test_answers_out_of_order_still_match_the_field(page: Page):
    """The answer for 10 arrives after the answer for 3; the page should still show 3."""
    held = ask_10_then_3(page)
    held.answer(3)
    expect(page.locator("#output")).to_have_text("3")
    held.answer(10)
    page.wait_for_timeout(200)  # let the late answer be handled
    expect(page.locator("#output")).to_have_text("3", timeout=1000)
