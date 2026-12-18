"""Run fixture-backed UI checks using Playwright and a local Chromium executable."""
import argparse
from threading import Thread

from playwright.sync_api import expect, sync_playwright

from fixture_server import serve


def set_coordinates(page, latitude, longitude):
    edit_flight_if_visible(page)
    if page.locator("#coordinate-controls").get_attribute("open") is None:
        page.get_by_text("Enter coordinates").click()
    page.get_by_label("Latitude").fill(str(latitude))
    page.get_by_label("Longitude").fill(str(longitude))
    page.get_by_role("button", name="Set pin").click()


def edit_flight_if_visible(page):
    edit = page.get_by_role("button", name="Edit flight details")
    if edit.is_visible():
        edit.click()


def check_flight(page, heading):
    page.get_by_role("button", name="Check flight").click()
    expect(page.get_by_role("heading", name=heading, exact=True)).to_be_visible()


def desktop_check(page, address):
    page.route("https://tiles.openfreemap.org/styles/liberty", lambda route: route.abort())
    page.goto(address)
    expect(page.locator("#layers path")).to_have_count(4)
    expect(page.get_by_text("Demo data", exact=True)).to_have_count(2)
    expect(page.locator("#timed-legend")).to_contain_text("Active at selected time")
    check_flight(page, "Check the highlighted fields.")
    expect(page.get_by_label("Latitude")).to_be_focused()

    page.locator("#map").click()
    expect(page.locator("#pin")).to_be_visible()
    expect(page.locator("#selection")).not_to_have_text("No pin selected")

    set_coordinates(page, 30.18, -97.69)
    check_flight(page, "Restriction applies")
    expect(page.get_by_text("Synthetic west sample cell A")).to_be_visible()
    expect(page.get_by_text("Synthetic west sample cell B")).to_be_visible()

    set_coordinates(page, 30.18, -97.65)
    expect(page.get_by_text("Flight details changed. Run a new check.")).to_be_visible()
    check_flight(page, "No restriction found in sample data")
    expect(page.get_by_text("Synthetic sample airspace dataset")).to_be_visible()

    set_coordinates(page, 30.20, -97.66)
    check_flight(page, "Restriction applies")
    expect(page.get_by_text("Synthetic timed sample dataset")).to_be_visible()
    edit_flight_if_visible(page)
    page.get_by_label("Planned flight time (UTC)").fill("2027-01-15T20:00")
    expect(page.locator("#timed-legend")).to_contain_text("Inactive at selected time")
    check_flight(page, "No restriction found in sample data")

    edit_flight_if_visible(page)
    page.get_by_label("Planned flight time (UTC)").fill("2027-01-15T18:00")
    set_coordinates(page, 30.18, -97.60)
    check_flight(page, "Coverage unknown")
    expect(page.get_by_text("No sources checked.")).to_be_visible()

    edit_flight_if_visible(page)
    page.get_by_label("Altitude (ft AGL)").fill("-1")
    check_flight(page, "Check the highlighted fields.")
    expect(page.get_by_label("Altitude (ft AGL)")).to_be_focused()

    page.get_by_label("Altitude (ft AGL)").fill("151")
    check_flight(page, "Could not check flight")
    expect(page.get_by_text("Try again.")).to_be_visible()


def mobile_check(page, address):
    page.route("https://tiles.openfreemap.org/styles/liberty", lambda route: route.abort())
    page.goto(address)
    expect(page.locator("#layers path")).to_have_count(4)
    page.locator("#map").tap()
    expect(page.locator("#pin")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth === window.innerWidth")
    set_coordinates(page, 30.20, -97.68)
    check_flight(page, "Restriction applies")
    expect(page.get_by_text("Synthetic west sample cell A")).to_be_visible()
    expect(page.get_by_text("Synthetic timed sample dataset")).to_be_visible()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", required=True)
    args = parser.parse_args()
    with serve(0) as server, sync_playwright() as playwright:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            browser = playwright.chromium.launch(executable_path=args.browser)
            address = f"http://127.0.0.1:{server.server_port}"
            desktop_check(browser.new_page(viewport={"width": 1280, "height": 900}), address)
            mobile_check(browser.new_page(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True), address)
            print("Desktop and mobile fixture checks passed.")
        finally:
            server.shutdown()
