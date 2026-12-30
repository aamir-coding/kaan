"""Optional Chrome smoke test for the dashboard. Requires Playwright and installed Chrome.

Uses a local, in-memory simulated plant. No USB device, site database or external service.
"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from run_demo import (DAY, DirectLink, Engine, GatewayServer, LiveSim, Notifier,
                      PlantTwin, Runner, Staff, Wiring, default_site)


def check(browser, url):
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    page.set_default_timeout(12000)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(url)
    page.wait_for_selector("#ov-kpi .stat")
    for h in [1, 6, 24]:
        page.click(f'[data-hours="{h}"]')
        assert page.locator(f'[data-hours="{h}"]').get_attribute("aria-pressed") == "true"
        assert page.evaluate("CHARTS.size") == 1
    page.click("#ov-fleet [data-state=idle]")
    page.wait_for_selector('[data-mf=idle][aria-pressed=true]')
    # Search must work before the Alerts screen has ever been opened.
    page.keyboard.press("Control+k")
    page.fill("#cmdk-q", "Open alerts")
    page.click('#cmdk-list a[href^="#/alerts/"]')
    page.wait_for_selector('[data-alert-id]:focus')
    page.evaluate("location.hash='#/floor'")
    group = page.locator('#f-todo a[href^="#/alerts/"]').first
    group.wait_for()
    assert not page.locator('#f-todo a[href*=","]').count()
    assert not group.locator("xpath=ancestor::li").locator("[data-ack]").count()
    group.click()
    page.wait_for_selector("[data-alert-id]:focus")
    page.evaluate("S.who='Browser test'")
    action = page.locator("[data-ack]").first
    for status, payload in [(409, {"error": "Already handled"}), (200, {"ok": False, "error": "Rejected"})]:
        page.route("**/sim/act", lambda r: r.fulfill(status=status, json=payload))
        action.click()
        page.get_by_text("Could not confirm. " + payload["error"]).wait_for()
        assert action.is_enabled() and "Action recorded" not in page.inner_text("#toasts")
        page.unroute("**/sim/act")
    page.route("**/api/overview*", lambda r: r.abort())
    page.wait_for_selector("#stale:visible")
    assert action.is_disabled()
    page.unroute("**/api/overview*")
    page.wait_for_selector("#stale", state="hidden")
    assert action.is_enabled()
    page.evaluate("location.hash='#/reports'")
    page.click('[data-week="1"]')
    page.click("[data-share]")
    assert page.input_value("#share-text").startswith("Simulated factory")
    page.keyboard.press("Escape")
    page.evaluate("location.hash='#/evidence'")
    page.wait_for_selector("#e-body .stat")
    assert "3.06%" in page.inner_text("#e-body")
    page.evaluate("location.hash='#/fan1'")
    page.click('[data-fn-time="900"]')
    assert page.inner_text("#fn-clock") == "15:00"
    page.click(".fn-view button:last-child")
    assert "0.16238" in page.inner_text(".fn-legend")
    with page.expect_download() as download:
        page.click("#fn-download")
    assert len(download.value.path().read_text().splitlines()) == 961
    assert not page.is_visible("#demo-root")
    for width in (320, 390, 1024, 1440):
        page.set_viewport_size({"width": width, "height": 850})
        for route in page.evaluate("Object.keys(PAGES)") + ["motors/W1"]:
            page.evaluate("r => location.hash='#/'+r", route)
            page.wait_for_function("r => document.body.dataset.page === r.split('/')[0]", arg=route)
            page.wait_for_function("() => !document.querySelector('#content .sk')")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (width, route)
            assert not page.is_visible("#stale"), (width, route)
    page.set_viewport_size({"width": 320, "height": 720})
    page.emulate_media(color_scheme="dark", reduced_motion="reduce")
    for lang in ("hi", "ta"):
        page.goto(url + "?lang=" + lang + "#/fan1")
        page.wait_for_selector("#fn-download")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert page.evaluate("document.documentElement.lang") == lang
    assert not errors, errors
    print("Dashboard, search, alert acknowledgements, offline recovery, reports and FAN1 replay passed.")


def check_tour(browser, url):
    """Test the judge route without posting to the gateway or changing the shared twin."""
    page = browser.new_page(viewport={"width": 1366, "height": 850}, has_touch=True)
    page.set_default_timeout(15000)
    writes, errors = [], []
    page.on("request", lambda r: writes.append(r.url) if r.method != "GET" else None)
    page.on("pageerror", lambda error: errors.append(str(error)))
    for lang in ("en", "hi", "ta"):
        page.goto(url + "?lang=" + lang + "#/overview")
        page.click('.actions [href="#/tour"]')
        page.wait_for_selector('[data-step="1"]')
        page.click(".tour-nav .primary")
        page.wait_for_selector('[data-step="2"]')
        assert page.locator(".tour-event").count() == 4
        page.click(".tour-nav .primary")
        out = page.locator("#credit-lab output")
        assert out.inner_text() == "0.10 kWh"
        page.uncheck('#credit-lab [name="ack"]')
        assert out.inner_text() == "0.00 kWh"
        page.check('#credit-lab [name="ack"]')
        page.press("#off-time", "End")
        assert out.inner_text() == "0.90 kWh"
        page.uncheck('#credit-lab [name="stop"]')
        assert out.inner_text() == "0.00 kWh" and page.is_disabled("#off-time")
        page.click(".tour-nav .primary")
        page.wait_for_selector('[data-step="4"] .tour-stat')
        assert "0.32429 Wh" in page.inner_text(".tour-visual")
        page.click(".tour-ref")
        page.wait_for_selector("#fn-clock")
        page.click("#tour-return a")
        page.wait_for_selector('[data-step="4"]')
        page.click(".tour-nav .primary")
        page.wait_for_selector("#tour-results b")
        assert "3.06%" in page.inner_text("#tour-results")
        page.click(".tour-nav .primary")
        page.wait_for_selector("#ov-kpi .stat")
        page.tap("#me")
        page.tap("[data-lang=ta]")
        page.wait_for_function("document.documentElement.lang === 'ta'")
        assert page.locator("#cmdk-q").get_attribute("placeholder") != "Search pages, motors and alerts"
        page.tap("#me")
        page.tap("[data-lang=en]")
        assert page.locator("#cmdk-q").get_attribute("placeholder") == "Search pages, motors and alerts"
        page.set_viewport_size({"width": 390 if lang == "en" else 320, "height": 844})
    page.goto(url + "?lang=hi#/floor")
    links = page.locator('.page-h .seg a').evaluate_all("anchors=>anchors.map(a=>a.search)")
    assert links == ["?lang=en", "?lang=hi", "?lang=ta"], links
    page.goto(url + "?lang=ta#/evidence")
    page.wait_for_function("""() => document.querySelectorAll('#e-body img.fig').length === 2 &&
        [...document.querySelectorAll('#e-body img.fig')].every(img =>
          img.src.startsWith('data:image/svg+xml') && img.complete && img.naturalWidth > 0)""")
    assert not errors and not writes, (errors, writes)
    page.close()
    print("Guided tour passed in all three languages without sending a write request.")


def check_standalone(browser, url):
    """Catch broken standalone routes, dropped locales and mobile or print regressions."""
    page = browser.new_page(viewport={"width": 320, "height": 800})
    page.set_default_timeout(12000)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("response", lambda r: errors.append(r.url) if r.status >= 400 else None)
    for lang in ("en", "hi", "ta"):
        for path in ("report", "commission", "floor", "labels", "phone", "phone.html", "setup", "classic"):
            page.goto(f"{url}{path}?lang={lang}")
            if path.startswith("phone"):
                frame = page.frame_locator("#f")
                frame.locator("#ov-kpi .stat").first.wait_for()
                assert frame.locator("html").get_attribute("lang") == lang
            elif path in ("report", "commission"):
                page.wait_for_function("document.querySelector('#doc').innerText.length > 30")
            elif path == "floor":
                page.wait_for_function("document.querySelector('#site').innerText.length > 0")
            elif path == "labels":
                page.wait_for_selector(".lab")
            elif path == "classic":
                page.wait_for_selector("#tab-today .meter")
            elif path == "setup":
                page.wait_for_function("document.querySelector('#body').innerText.length > 30")
            assert page.evaluate("document.documentElement.lang") == lang, (path, lang)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (path, lang)
            if path in ("report", "commission", "labels"):
                assert page.pdf(format="A4", print_background=True).startswith(b"%PDF")
    assert not errors, errors
    page.close()
    print("Standalone pages, labels and A4 reports passed in English, Hindi and Tamil.")


def fixture():
    site = default_site()
    engine = Engine(site)
    twin = PlantTwin(site, seed=7, health=True)
    link = DirectLink(engine)
    staff = Staff(twin, link, adoption=.75, leak_target=.18, seed=7)
    runner = Runner(twin, link, staff, wiring=Wiring(site, seed=7))
    runner.at(15 * DAY + 480, lambda: twin.inject_bearing_fault("W1", "outer", .04))
    runner.at(17 * DAY + 540, lambda: twin.set_extra_draw("G1", 1.12))
    runner.run_until(23 * DAY + 635)
    live = LiveSim(runner, speed=1, lock=engine.lock)
    live.paused = True
    return engine, live


def main():
    engine, live = fixture()
    server = GatewayServer(engine, host="127.0.0.1", port=0, live=live)
    server.notifier = Notifier(engine)
    server.start()
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel="chrome")
            check(browser, f"http://127.0.0.1:{server.server_port}/")
            check_tour(browser, f"http://127.0.0.1:{server.server_port}/")
            check_standalone(browser, f"http://127.0.0.1:{server.server_port}/")
            browser.close()
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    main()
