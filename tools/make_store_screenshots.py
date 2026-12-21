#!/usr/bin/env python3
"""Capture clean Play Store screenshots (1170x2340) from the bundled offline web UI.

Dev-only helper. Requires Playwright + Chromium:
    PLAYWRIGHT_BROWSERS_PATH=... python3 tools/make_store_screenshots.py
Writes store-assets/screenshots/*.png
"""
import functools
import http.server
import socketserver
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
WWW = ROOT / "app/src/main/assets/www"
OUT = ROOT / "store-assets/screenshots"
OUT.mkdir(parents=True, exist_ok=True)

FONT_FIX = "body, body *{font-family:'Liberation Sans','Noto Sans CJK KR',sans-serif !important}"
VIEWPORT = {"width": 390, "height": 780}


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def serve():
    handler = functools.partial(Handler, directory=str(WWW))
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, port


def new_page(browser, url, lang):
    ctx = browser.new_context(viewport=VIEWPORT, device_scale_factor=3, is_mobile=True, has_touch=True)
    ctx.add_init_script(f"try{{localStorage.setItem('ptg_lang','{lang}');}}catch(e){{}}")
    page = ctx.new_page()
    page.goto(url)
    page.add_style_tag(content=FONT_FIX)
    page.wait_for_selector(".hero h2")
    return ctx, page


def main():
    httpd, port = serve()
    url = f"http://127.0.0.1:{port}/index.html"
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox"])

        # 1. Korea guides — English
        ctx, page = new_page(browser, url, "en")
        page.screenshot(path=str(OUT / "01-guides-korea-en.png"))
        ctx.close()

        # 2. Korea guides — Korean
        ctx, page = new_page(browser, url, "ko")
        page.screenshot(path=str(OUT / "02-guides-korea-ko.png"))
        # 3. Article (Korean interface)
        page.click('.guide-card[data-id="incheon-airport-to-seoul-2026-27-night-bus-limousine-taxi-exchange-cards"]')
        page.wait_for_selector("#articleView:not(.hidden) h1")
        page.screenshot(path=str(OUT / "03-article-ko.png"))
        page.click("#articleBack")
        # 4. Tools
        page.click('[data-action="tab"][data-tab="tools"]')
        page.wait_for_selector("#convResult .big")
        page.fill("#dutyPrice", "50000")
        page.evaluate("document.querySelector('#main').scrollTop = 420")
        page.wait_for_timeout(150)
        page.screenshot(path=str(OUT / "04-tools-ko.png"))
        # 5. Checklist with a few ticks
        page.click('[data-action="tab"][data-tab="checklist"]')
        page.wait_for_selector("#checkCount")
        rows = page.locator(".check-row")
        for i in range(3):
            rows.nth(i).click()
        page.wait_for_timeout(250)
        page.screenshot(path=str(OUT / "05-checklist-ko.png"))
        # 6. Essentials — phrases
        page.click('[data-action="tab"][data-tab="essentials"]')
        page.wait_for_selector(".phrase-card")
        page.locator("#phraseList").scroll_into_view_if_needed()
        page.evaluate("document.querySelector('#main').scrollTop -= 90")
        page.wait_for_timeout(150)
        page.screenshot(path=str(OUT / "06-phrases-ko.png"))
        ctx.close()

        # 7. Europe Rail guides — English
        ctx, page = new_page(browser, url, "en")
        page.click('[data-action="country"][data-country="europe"]')
        page.wait_for_selector('.chip.active[data-country="europe"]')
        page.wait_for_timeout(150)
        page.screenshot(path=str(OUT / "07-guides-europe-en.png"))
        # 8. Article — English
        page.click('.guide-card[data-id="eurail-renamed-global-pass-2026"]')
        page.wait_for_selector("#articleView:not(.hidden) h1")
        page.evaluate("document.querySelector('#articleScroll').scrollTop = 520")
        page.wait_for_timeout(150)
        page.screenshot(path=str(OUT / "08-article-en.png"))
        ctx.close()

        browser.close()
    httpd.shutdown()
    for f in sorted(OUT.glob("*.png")):
        print(f.name, f.stat().st_size)


if __name__ == "__main__":
    main()
