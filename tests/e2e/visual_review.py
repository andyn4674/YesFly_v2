"""Capture the Austin map for design review with an explicit pytest invocation."""

from pathlib import Path
from struct import unpack

import pytest
from playwright.sync_api import expect

from test_austin import BROWSER_CASES, assert_lookup, check_flight, expect_result, set_flight
from test_basemap import STYLE, STYLE_URL


@pytest.mark.parametrize(
    "layout,width,height",
    [
        pytest.param("desktop", 1440, 900, id="desktop", marks=pytest.mark.browser_context_args(
            viewport={"width": 1440, "height": 900},
        )),
        pytest.param("mobile", 390, 844, id="mobile", marks=pytest.mark.browser_context_args(
            viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
        )),
    ],
)
@pytest.mark.parametrize(
    "state,case_id",
    [("initial", None), ("restriction", "overlap"), ("unknown", "outside-coverage")],
    ids=["initial", "restriction", "unknown"],
)
def test_capture_review_screenshot(page, pytestconfig, layout, width, height, state, case_id):
    page.route(
        STYLE_URL,
        lambda route: route.fulfill(json=STYLE, headers={"Access-Control-Allow-Origin": "*"}),
    )
    page.goto("/")
    expect(page.locator("#basemap")).to_have_attribute("aria-hidden", "false")
    expect(page.locator("#basemap canvas")).to_be_visible()
    if case_id:
        if state == "unknown":
            page.get_by_role("button", name="Zoom out", exact=True).click()
        case = next(case for case in BROWSER_CASES if case["id"] == case_id)
        set_flight(page, case["request"])
        submit = page.get_by_role("button", name="Check flight", exact=True)
        expect_result(page, assert_lookup(check_flight(page, submit.click), case))

    screenshot = Path(pytestconfig.getoption("output")) / "screenshots" / f"{layout}-{state}.png"
    page.screenshot(path=screenshot, animations="disabled", caret="hide", scale="css")
    assert screenshot.is_file(), f"Missing screenshot: {screenshot}"
    with screenshot.open("rb") as png:
        header = png.read(24)
    assert header[:8] == b"\x89PNG\r\n\x1a\n"
    assert unpack(">II", header[16:24]) == (width, height)
