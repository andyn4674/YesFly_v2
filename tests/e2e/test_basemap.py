"""Exercise the interactive basemap without contacting the tile provider."""

import pytest
from playwright.sync_api import expect


STYLE_URL = "https://tiles.openfreemap.org/styles/liberty"
STYLE = {
    "version": 8,
    "sources": {
        "context": {
            "type": "geojson",
            "data": {"type": "FeatureCollection", "features": []},
            "attribution": "OpenStreetMap contributors",
        },
    },
    "layers": [
        {"id": "ground", "type": "background", "paint": {"background-color": "#eef0e9"}},
        {"id": "context", "type": "circle", "source": "context"},
    ],
}


@pytest.fixture
def basemap_page(page):
    page.route(STYLE_URL, lambda route: route.fulfill(json=STYLE, headers={"Access-Control-Allow-Origin": "*"}))
    page.goto("/")
    expect(page.locator("#basemap")).to_be_visible()
    expect(page.get_by_text("OpenStreetMap contributors")).to_be_visible()
    return page


def check_flight(page):
    with page.expect_response(lambda response: response.url.endswith("/api/flight-check")) as pending:
        page.get_by_role("button", name="Check flight", exact=True).click()
    response = pending.value
    assert response.ok
    return response.json()


def test_camera_movement_preserves_result_and_pin_drag_invalidates_it(basemap_page):
    page = basemap_page
    page.get_by_text("Enter coordinates", exact=True).click()
    page.get_by_label("Latitude").fill("30.20")
    page.get_by_label("Longitude").fill("-97.68")
    page.get_by_role("button", name="Set pin").click()
    assert check_flight(page)["matchedRestrictionIds"] == ["sample-zone-100", "sample-zone-timed"]
    result = page.get_by_role("heading", name="Restriction applies", exact=True)
    expect(result).to_be_visible()

    pin = page.locator("#basemap .maplibregl-marker")
    before = pin.bounding_box()
    selection = page.locator("#selection").text_content()
    canvas = page.locator("#basemap canvas").bounding_box()
    x, y = canvas["x"] + canvas["width"] * .75, canvas["y"] + canvas["height"] * .6
    page.mouse.move(x, y)
    page.mouse.down()
    page.mouse.move(x - 65, y + 20, steps=8)
    page.mouse.up()
    assert abs(pin.bounding_box()["x"] - before["x"]) > 20
    expect(result).to_be_visible()

    before_zoom = pin.bounding_box()
    page.get_by_role("button", name="Zoom in", exact=True).click()
    assert abs(pin.bounding_box()["x"] - before_zoom["x"]) > 5
    page.get_by_role("button", name="Reset to Austin", exact=True).click()
    expect(result).to_be_visible()
    assert page.locator("#selection").text_content() == selection

    position = pin.bounding_box()
    x, y = position["x"] + position["width"] / 2, position["y"] + position["height"] / 2
    page.mouse.move(x, y)
    page.mouse.down()
    page.mouse.move(x + 45, y - 20, steps=9)
    page.mouse.up()
    expect(page.locator("#selection")).not_to_have_text(selection)
    expect(page.locator("#result-content")).to_contain_text("Flight details changed. Run a new check.")
    expect(result).to_have_count(0)


def test_double_click_places_a_pin_without_zooming(basemap_page):
    page = basemap_page
    canvas = page.locator("#basemap canvas")
    canvas.click()
    expect(page.locator("#basemap .maplibregl-marker")).to_be_visible()
    check_flight(page)
    selection = page.locator("#selection").text_content()
    scale = page.locator("#basemap .maplibregl-ctrl-scale")
    before = scale.inner_text()
    bounds = canvas.bounding_box()
    page.clock.install()
    canvas.dblclick(position={"x": bounds["width"] * .3, "y": bounds["height"] * .5}, delay=480)
    page.clock.run_for(700)
    expect(page.locator("#selection")).not_to_have_text(selection)
    expect(page.locator("#result-content")).to_contain_text("Flight details changed. Run a new check.")
    expect(scale).to_have_text(before)


@pytest.mark.browser_context_args(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
def test_mobile_attribution_is_above_result_sheet(basemap_page):
    page = basemap_page
    page.locator("#basemap canvas").tap()
    pin = page.locator("#basemap .maplibregl-marker")
    expect(pin).to_be_visible()
    check_flight(page)

    attribution = page.locator("#basemap .maplibregl-ctrl-attrib")
    expect(attribution).to_be_in_viewport()
    credit = attribution.bounding_box()
    sheet = page.get_by_role("complementary", name="Flight check panel").bounding_box()
    assert credit["y"] + credit["height"] <= sheet["y"] + 1


@pytest.mark.browser_context_args(viewport={"width": 667, "height": 375}, is_mobile=True, has_touch=True)
def test_landscape_camera_controls_are_clear_of_result_sheet(basemap_page):
    page = basemap_page
    page.locator("#basemap canvas").tap()
    expect(page.locator("#basemap .maplibregl-marker")).to_be_visible()
    check_flight(page)
    result = page.locator(".result-status h3")
    status = result.inner_text()
    for name in ("Zoom out", "Reset to Austin"):
        button = page.get_by_role("button", name=name, exact=True)
        assert button.evaluate("""element => {
            const rect = element.getBoundingClientRect();
            return element.contains(document.elementFromPoint(
                rect.x + rect.width / 2, rect.y + rect.height / 2));
        }"""), name
        button.tap()
    expect(result).to_have_text(status)


def test_style_failure_keeps_grid_and_lookup_available(page):
    page.route(STYLE_URL, lambda route: route.abort())
    page.goto("/")
    expect(page.get_by_text("Basemap unavailable", exact=False)).to_be_visible()
    expect(page.locator("#map")).to_be_visible()
    page.locator("#map").click()
    assert check_flight(page)["status"] in {"restriction_applies", "no_restriction_found", "unknown"}
