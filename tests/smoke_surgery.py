"""Run after build_site.py. Optionally pass a screenshot directory."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from shutil import which
import sys
from threading import Thread

from playwright.sync_api import sync_playwright, expect


def check(page, base, mobile):
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.set_default_timeout(5000)
    card = page.locator(".surgery-calculator")
    selected = '[aria-pressed="true"]'
    for route, procedure, equipment in [
        ("", "bullet", "TerjeSurgicalKit"),
        ("tools", "bullet", "TerjeSurgicalKit"),
        ("item/TerjeSurgicalTool_White", "bullet", "TerjeSurgicalTool_ColorBase"),
        ("condition/stab_wound", "stab", "TerjeSurgicalKit"),
        ("condition/internal_injury", "internal", "TerjeSurgicalKit"),
        ("condition/bullet_wound", "bullet", "TerjeSurgicalKit"),
        ("procedures", "bullet", "TerjeSurgicalKit"),
    ]:
        page.goto(base + route)
        page.wait_for_function("() => window.scrollY === 0")
        expect(card.locator(".wound-tiles button" + selected)).to_have_attribute("data-id", procedure)
        expect(card.locator(".equipment-tiles button" + selected)).to_have_attribute("data-id", equipment)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), route

    def choose(key):
        button = card.locator(f'button[data-id="{key}"]')
        if mobile:
            button.tap()
        else:
            button.focus()
            button.press("Space")
            expect(button).to_be_focused()
        expect(button).to_have_attribute("aria-pressed", "true")

    count = card.locator(".wound-count input").first
    attempts = card.locator(".attempt-control input")
    primary = card.locator(".primary-result .metric")
    count.fill("3")
    expect(card.locator(".wound-tiles .game-badge-value")).to_have_text("3")
    expect(primary).to_have_text("50%")
    choose("SewingKit")
    expect(attempts).to_have_value("1")
    expect(card.locator(".supply-warning")).to_be_visible()
    choose("TerjeSurgicalKit")
    rank, speed = card.locator("select").all()
    rank.select_option("3")
    level = card.get_by_label("Operator Medicine level")
    level.fill("0")
    expect(primary).to_have_text("50%")
    level.fill("15")
    expect(primary).not_to_have_text("50%")
    speed.select_option("2")
    expect(card.locator(".calc-results")).to_contain_text("22.5 s")
    choose("internal")
    expect(count).to_be_hidden()
    expect(card.locator(".game-badge-value")).to_have_count(0)
    expect(rank).to_have_value("")
    choose("stab")
    rank.select_option("1")
    card.get_by_label("Clean bandages", exact=True).fill("2")
    expect(card.locator(".primary-result")).to_contain_text("(3)")
    choose("bullet")
    expect(rank).to_have_value("3")
    expect(speed).to_have_value("2")
    expect(count).to_have_value("3")
    card.locator("summary").click()
    expect(card).to_contain_text("Sepsis Resistance")
    assert card.evaluate("n => n.scrollWidth <= n.clientWidth")
    assert not errors, errors
    if len(sys.argv) > 1:
        path = Path(sys.argv[1])
        path.mkdir(parents=True, exist_ok=True)
        page.evaluate("window.scrollTo(0,0)")
        page.wait_for_function("() => [...document.querySelectorAll('.surgery-calculator img')].every(i => i.naturalWidth)")
        page.screenshot(path=path / ("mobile.png" if mobile else "desktop.png"), full_page=True)


with ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory="dist")) as server:
    Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=which("chromium"))
        for width in (1440, 390):
            page = browser.new_page(viewport={"width": width, "height": 900}, has_touch=width == 390)
            check(page, f"http://127.0.0.1:{server.server_port}/website/#", width == 390)
            print("Surgery passed at", width)
            page.close()
        browser.close()
    server.shutdown()
