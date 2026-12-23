"""Optional smoke test after build_site.py, with Playwright and Chromium."""
import json
import re
from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from shutil import which
from threading import Thread

from playwright.sync_api import sync_playwright

routes = json.loads(Path(__file__).with_name("fixtures").joinpath("calculator-routes.json").read_text())

with ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory="dist")) as server:
    Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=which("chromium"))
        page = browser.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.set_default_timeout(5000)
        page.on("response", lambda r: errors.append(r.url) if r.status >= 400 else None)
        page.goto(f"http://127.0.0.1:{server.server_port}/website/#condition/food_poisoning")
        results = page.locator(".treatment-results")
        page.locator(".treatment-severity-option").first.click()
        page.locator(".treatment-candidate-available").first.click()
        initial = results.inner_text()
        assert "Zero without treatment" in initial
        page.locator(".treatment-severity-option").last.click()
        assert "Starting internal value: 3 to 5" in results.inner_text() and initial != results.inner_text()
        page.locator(".treatment-candidate-available").last.click()
        assert "Zero after one application" in results.inner_text()
        for width in (1280, 390):
            page.set_viewport_size({"width": width, "height": 844})
            for route in ("", "items", "item/TerjePillsCharcoalTablets", "condition/sleep",
                          "crafting", "crafting/fishing", "crafting/CraftCourierBag", "training", "guides/fresh-spawn", "guides/first-food", "guides/starting-levels",
                          "skill/surv/survinst", "skills", "character", "planner", "condition/food_poisoning", *routes):
                page.goto(f"http://127.0.0.1:{server.server_port}/website/#{route}", wait_until="networkidle")
                content = page.locator("#app").inner_text()
                print(width, route, content[:45])
                assert len(content) > 60
                if route == "crafting":
                    page.get_by_label("Recipe category").select_option(label="Fishing")
                    page.get_by_label("Search recipes").fill("wooden hook craftsman")
                    page.locator('.craft-list a[href="#crafting/CraftWoodenHook"]').click()
                    page.get_by_text("Wooden Hook", exact=True).first.wait_for()
                    assert "3 HP base wear" in page.locator("#app").inner_text()
                if route == "crafting/fishing":
                    assert "Hunting Knife" in content and "Skillful Hands" in content
                if route == "crafting/CraftCourierBag":
                    assert "Burlap Sack" in content and "Rope" in content
                if route == "training":
                    assert "Skill Leveling & XP Sources" in content
                    page.get_by_label("Filter by skill").select_option("fish")
                    assert "Catch fish" in page.locator("#app table").first.inner_text()
                    assert page.locator("#app table").count() == 1
                    assert page.locator("#app .skill-icon-label img").count() >= 4
                if route == "guides/starting-levels":
                    page.get_by_text("10 starting levels", exact=False).first.click()
                    assert "1,450 XP to go" in page.locator("#app").inner_text()
                if route == "condition/sleep":
                    assert "Sleep & energy drink calculator" in content
                    page.get_by_label("Energy drink amount in ml").fill("200")
                    assert page.locator("#app").inner_text() != content
                if route == "procedures":
                    assert page.locator("#app select").count()
                    metric = page.locator("#app .metric")
                    before = metric.all_inner_texts()
                    page.locator(".surgery-calculator .attempt-control input").press("ArrowDown")
                    assert before and before != metric.all_inner_texts()
                if route in routes:
                    kind = routes[route]
                    if kind == "information":
                        assert "Overdose" in content and not page.locator(".calculator").count()
                    else:
                        assert page.locator(".calculator").count(), route
                        for control in page.locator(".calculator input, .calculator select").all():
                            control.dispatch_event("input")
                            control.dispatch_event("change")
                    if kind == "treatment":
                        choices = page.locator(".treatment-candidate-available")
                        assert choices.count(), route
                        for choice in choices.all():
                            choice.click()
                            assert choice.get_attribute("aria-pressed") == "true", route
                            assert results.locator(".metric").first.is_visible(), route
                            assert not re.search(r"NaN|undefined|Infinity", results.inner_text()), route
                    assert not re.search(r"NaN|undefined|Infinity|Catalog unavailable",
                                         page.locator("#app").inner_text()), route
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), route
        assert not errors, errors
        browser.close()
    server.shutdown()
