"""Optional smoke test after build_site.py, with Playwright and Chromium."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from shutil import which
from threading import Thread

from playwright.sync_api import sync_playwright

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
                          "procedures", "skills", "character", "planner", "condition/food_poisoning"):
                page.goto(f"http://127.0.0.1:{server.server_port}/website/#{route}", wait_until="networkidle")
                content = page.locator("#app").inner_text()
                print(width, route, content[:45])
                assert len(content) > 60
                if route == "condition/sleep":
                    assert "Sleep & energy drink calculator" in content
                    page.get_by_label("Energy drink amount in ml").fill("200")
                    assert page.locator("#app").inner_text() != content
                if route == "procedures":
                    assert page.locator("#app select").count()
                    metric = page.locator("#app .metric")
                    before = metric.all_inner_texts()
                    page.locator(".surgery-calculator .attempt-control input").press("Home")
                    assert before and before != metric.all_inner_texts()
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), route
        assert not errors, errors
        browser.close()
    server.shutdown()
