"""Exercise the Austin demo through its real HTTP API and browser UI."""

import json
from pathlib import Path

import pytest
from playwright.sync_api import expect


ROOT = Path(__file__).resolve().parents[2]
CASES = json.loads((ROOT / "fixtures/contract/lookup-cases.json").read_text(encoding="utf-8"))
BROWSER_CASES = [case for case in CASES if case["httpStatus"] == 200]
HEADINGS = {
    "restriction_applies": "Restriction applies",
    "no_restriction_found": "No restriction found in sample data",
    "unknown": "Coverage unknown",
}
CHECK_PATH = "/api/flight-check"


@pytest.fixture
def grid_basemap(page):
    page.route("https://tiles.openfreemap.org/styles/liberty", lambda route: route.abort())


@pytest.fixture(scope="session")
def flight_api(playwright, base_url):
    request = playwright.request.new_context(base_url=base_url)
    yield request
    request.dispose()


def test_serves_generated_demo_data(flight_api):
    response = flight_api.get("/demo-data.json")
    assert response.ok
    assert response.body() == (ROOT / "data/generated/austin-demo.json").read_bytes()


def assert_lookup(response, case):
    assert response.status == case["httpStatus"]
    result = response.json()
    expected = case["response"]
    if response.status == 200:
        for field in ("status", "matchedRestrictionIds", "sources"):
            assert result[field] == expected[field]
        assert result["reason"].strip()
    else:
        assert result["error"]["code"] == expected["error"]["code"]
        assert result["error"]["fields"].keys() == expected["error"]["fields"].keys()
        assert result["error"]["message"].strip()
    return result


@pytest.mark.parametrize("case", CASES, ids=[case["id"] for case in CASES])
def test_flight_api_contract(flight_api, case):
    response = flight_api.post(
        CHECK_PATH,
        data=json.dumps(case["request"]),
        headers={"Content-Type": "application/json"},
    )
    assert_lookup(response, case)


def set_flight(page, flight):
    page.get_by_text("Enter coordinates", exact=True).click()
    page.get_by_label("Latitude").fill(str(flight["latitude"]))
    page.get_by_label("Longitude").fill(str(flight["longitude"]))
    page.get_by_role("button", name="Set pin").click()
    page.locator("#plannedAt").fill(flight["plannedAt"].removesuffix("Z"))
    page.locator("#altitudeFtAgl").fill(str(flight["altitudeFtAgl"]))


def check_flight(page, action):
    with page.expect_response(lambda response: response.url.endswith(CHECK_PATH)) as pending:
        action()
    return pending.value


def expect_result(page, result):
    panel = page.locator("#result-content")
    expect(panel.get_by_role("heading", name=HEADINGS[result["status"]], exact=True)).to_be_visible()
    expect(panel).to_contain_text(result["reason"])
    for source in result["sources"]:
        expect(panel).to_contain_text(source["name"])
    if result["status"] == "unknown":
        expect(panel).to_contain_text("No sources checked.")


def test_desktop_pointer_and_loading(page, grid_basemap):
    page.goto("/")
    expect(page.get_by_text("Demo data", exact=True)).to_have_count(2)
    expect(page.locator("#layers .map-layer")).to_have_count(4)
    for limit in ("100 ft", "200 ft", "50 ft"):
        expect(page.locator(".map-key")).to_contain_text(limit)
    expect(page.locator("#timed-legend")).to_contain_text("Active at selected time")

    page.locator("#map").click()
    expect(page.locator("#pin")).to_be_visible()
    held_requests = []
    page.route("**" + CHECK_PATH, held_requests.append)
    with page.expect_request(lambda request: request.url.endswith(CHECK_PATH)):
        page.get_by_role("button", name="Check flight", exact=True).click()
    expect(page.locator("#result-content")).to_contain_text("Checking flight")
    expect(page.locator("#check")).to_be_disabled()
    response = check_flight(page, held_requests[0].continue_)
    assert response.ok
    expect_result(page, response.json())


@pytest.mark.parametrize("case", BROWSER_CASES, ids=[case["id"] for case in BROWSER_CASES])
def test_map_result_matches_live_api(page, grid_basemap, case):
    page.goto("/")
    set_flight(page, case["request"])
    response = check_flight(page, page.get_by_role("button", name="Check flight", exact=True).click)
    expect_result(page, assert_lookup(response, case))
    if case["id"] == "timed-end":
        expect(page.locator("#timed-legend")).to_contain_text("Inactive at selected time")


@pytest.mark.browser_context_args(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
def test_mobile_pin_and_lookup(page, grid_basemap):
    page.goto("/")
    expect(page.locator("#layers .map-layer")).to_have_count(4)
    assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
    page.locator("#map").tap()
    expect(page.locator("#pin")).to_be_visible()
    response = check_flight(page, page.get_by_role("button", name="Check flight", exact=True).tap)
    assert response.ok
    expect_result(page, response.json())


def test_input_edits_validation_and_failed_request(page, grid_basemap):
    page.goto("/")
    outside = next(case for case in BROWSER_CASES if case["id"] == "outside-coverage")
    set_flight(page, outside["request"])
    submit = page.get_by_role("button", name="Check flight", exact=True).click
    expect_result(page, assert_lookup(check_flight(page, submit), outside))

    page.get_by_role("button", name="Edit flight details").click()
    altitude = page.locator("#altitudeFtAgl")
    altitude.fill("-1")
    expect(page.locator("#result-content")).to_contain_text("Flight details changed. Run a new check.")
    submit()
    expect(page.locator("#altitudeFtAgl-error")).not_to_be_empty()
    expect(altitude).to_be_focused()

    altitude.fill("150")
    page.route("**" + CHECK_PATH, lambda route: route.abort())
    submit()
    expect(page.get_by_role("heading", name="Could not check flight")).to_be_visible()
    expect(page.get_by_role("heading", name="Coverage unknown")).to_have_count(0)


@pytest.mark.browser_context_args(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
def test_mobile_result_sheet_and_edit(page, grid_basemap):
    page.goto("/")
    expect(page.locator("#layers .map-layer")).to_have_count(4)
    page.locator("#map").tap()
    expect(page.locator("#pin")).to_be_visible()

    overlap = next(case for case in BROWSER_CASES if case["id"] == "overlap")
    flight = {**overlap["request"], "plannedAt": "2027-01-15T18:15:00Z", "altitudeFtAgl": 175}
    set_flight(page, flight)
    original_time = page.locator("#plannedAt").input_value()
    submit = page.get_by_role("button", name="Check flight", exact=True)
    expect_result(page, assert_lookup(check_flight(page, submit.tap), overlap))

    edit = page.get_by_role("button", name="Edit flight details")
    expect(edit).to_be_visible()
    sheet = page.get_by_role("complementary", name="Flight check panel")
    sheet_bounds = sheet.bounding_box()
    assert sheet_bounds["y"] > 0
    assert abs(sheet_bounds["y"] + sheet_bounds["height"] - page.viewport_size["height"]) <= 1
    expect(page.locator("#flight-form")).to_be_hidden()

    layers = page.get_by_role("button", name="Layers")
    layers.tap()
    expect(layers).to_have_attribute("aria-expanded", "true")
    expect(page.get_by_role("heading", name="Map legend")).to_be_visible()
    layers.tap()

    edit.tap()
    expect(page.locator("#plannedAt")).to_have_value(original_time)
    expect(page.locator("#altitudeFtAgl")).to_have_value(str(flight["altitudeFtAgl"]))
    expect(page.locator("#pin")).to_be_visible()
    page.locator("#altitudeFtAgl").fill("151")
    expect(page.locator("#result-content")).to_contain_text("Flight details changed. Run a new check.")
    expect(page.get_by_role("heading", name="Restriction applies")).to_have_count(0)


@pytest.mark.browser_context_args(viewport={"width": 667, "height": 375}, is_mobile=True, has_touch=True)
def test_landscape_sheet_exposes_result(page, grid_basemap):
    page.goto("/")
    expect(page.locator("#layers .map-layer")).to_have_count(4)
    page.locator("#map").tap()
    response = check_flight(page, page.get_by_role("button", name="Check flight", exact=True).tap)
    assert response.ok
    heading = page.get_by_role("heading", name=HEADINGS[response.json()["status"]], exact=True)
    expect(heading).to_be_focused()
    expect(heading).to_be_in_viewport(ratio=1)
