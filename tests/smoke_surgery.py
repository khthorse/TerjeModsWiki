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
        expect(card.locator(".supply-row")).to_have_count(5)
        expect(card.locator(".attempt-control input")).to_have_value("1" if equipment.endswith("ColorBase") else "5")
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
    rows = card.locator(".supply-row")
    expect(rows).to_have_count(5)
    expect(card.locator(".equipment-tiles small")).to_have_text([
        "Capacity unknown", "1 attempt (inferred)", "5 attempts when full",
        "10 attempts when full", "20 attempts when full"])
    count.fill("9")
    expect(card.get_by_label("Increase Retained bullets")).to_be_disabled()
    count.fill("1.5")
    expect(count).to_have_attribute("aria-invalid", "true")
    expect(rows.first).to_be_hidden()
    count.fill("0")
    expect(card.get_by_label("Decrease Retained bullets")).to_be_disabled()
    plus = card.get_by_label("Increase Retained bullets")
    plus.tap() if mobile else plus.click()
    expect(count).to_have_value("1")
    count.press("ArrowUp")
    expect(count).to_have_value("2")
    count.fill("3")
    expect(rows.locator(".supply-values div:nth-child(3) strong")).to_have_text(["61", "30", "11", "8", "8"])
    items = rows.locator(".supply-values div:last-child strong")
    expect(items).to_have_text(["Unknown", "30", "3", "1", "1"])
    observed = card.locator(".supply-planner input")
    observed.fill("4")
    expect(items.first).to_have_text("16")
    observed.fill("")
    goal = card.locator(".supply-planner select")
    goal.select_option("99")
    expect(items.nth(1)).to_have_text("39")
    goal.select_option("95")
    expect(card.locator(".wound-tiles .game-badge-value")).to_have_text("3")
    expect(primary).to_have_text("50%")
    choose("SewingKit")
    expect(attempts).to_have_value("1")
    expect(rows.first).to_be_visible()
    expect(card.locator(".supply-warning")).to_be_visible()
    attempts.fill("500")
    expect(primary).to_have_text(">99.9%")
    choose("TerjeSurgicalKit")
    rank, speed = card.locator(".surgery-skills select").all()
    rank.select_option("3")
    level = card.get_by_label("Operator Medicine level", exact=True)
    expect(level).to_have_value("")
    expect(primary).to_have_text("50%")
    level.fill("0")
    expect(primary).to_have_text("50%")
    level.fill("15")
    expect(primary).not_to_have_text("50%")
    expect(items.nth(2)).to_have_text("2")
    level.fill("")
    expect(primary).to_have_text("50%")
    level.fill("15")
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
    card.locator(".surgery-skills summary").click()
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
