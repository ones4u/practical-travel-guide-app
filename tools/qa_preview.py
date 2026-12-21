#!/usr/bin/env python3
"""Local QA for the offline web bundle using headless Chromium (dev-only helper).

Usage:
    PLAYWRIGHT_BROWSERS_PATH=/workspace/tmp/pw-browsers python3 tools/qa_preview.py /workspace/tmp/qa
"""
import functools
import http.server
import socketserver
import sys
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

WWW = Path(__file__).resolve().parent.parent / "app/src/main/assets/www"
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "/workspace/tmp/qa")
OUT.mkdir(parents=True, exist_ok=True)


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def serve():
    handler = functools.partial(Handler, directory=str(WWW))
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, port


def main():
    httpd, port = serve()
    base = f"http://127.0.0.1:{port}/index.html"
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox"])
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        page = ctx.new_page()
        page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)
        page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))

        page.goto(base)
        page.add_style_tag(content="body, body *{font-family:'Liberation Sans','Noto Sans CJK KR',sans-serif !important}")
        page.wait_for_selector(".hero h2")
        print("hero:", page.inner_text(".hero h2"), "| cards:", page.locator(".guide-card").count())
        page.screenshot(path=str(OUT / "01-guides-korea.png"), full_page=False)

        # country switch
        for cid, expect in [("japan", 3), ("thailand", 3), ("europe", 19)]:
            page.click(f'[data-action="country"][data-country="{cid}"]')
            page.wait_for_selector(f'.chip.active[data-country="{cid}"]')
            n = page.locator(".guide-card").count()
            print("country", cid, "cards", n, "ok" if n == expect else "MISMATCH")
            if cid == "europe":
                page.screenshot(path=str(OUT / "02-guides-europe.png"))
        # scroll down europe guides
        page.evaluate("document.querySelector('#main').scrollTop = 900")
        page.wait_for_timeout(150)
        page.screenshot(path=str(OUT / "03-guides-europe-scrolled.png"))

        # open an article
        page.evaluate("document.querySelector('#main').scrollTop = 0")
        page.click('.guide-card[data-id="eurail-renamed-global-pass-2026"]')
        page.wait_for_selector("#articleView:not(.hidden) h1")
        print("article h1:", page.inner_text("#articleBody h1")[:70])
        print("article tables:", page.locator("#articleBody .table-wrap").count())
        page.screenshot(path=str(OUT / "04-article-top.png"))
        page.evaluate("document.querySelector('#articleScroll').scrollTop = 700")
        page.wait_for_timeout(150)
        page.screenshot(path=str(OUT / "05-article-body.png"))
        # bookmark in article
        page.click("#articleBookmark")
        print("bookmark pressed:", page.get_attribute("#articleBookmark", "class"))
        # click a related link
        rel = page.locator("#articleBody .related a").first
        if rel.count():
            rel.click()
            page.wait_for_timeout(300)
            print("related opened:", page.inner_text("#articleBody h1")[:60])
        # back via JS bridge contract
        r = page.evaluate("window.onAndroidBack()")
        print("android back ->", r, "hidden:", page.locator("#articleView.hidden").count())
        page.screenshot(path=str(OUT / "06-after-back.png"))

        # Tools
        page.click('[data-action="tab"][data-tab="tools"]')
        page.wait_for_selector("#convResult .big")
        print("convert 100 USD ->", page.inner_text("#convResult .big"))
        page.fill("#convAmount", "250000")
        print("convert 250000 ->", page.inner_text("#convResult .big"))
        page.click('[data-action="quick-pair"][data-from="JPY"][data-to="KRW"]')
        page.wait_for_selector("#convResult .big")
        print("quick pair JPY->KRW:", page.inner_text("#convResult .rate-line"))
        page.fill("#dutyPrice", "50000")
        print("duty korea:", page.inner_text("#dutyResult .big"), "|", page.inner_text("#dutyResult .duty-status"))
        page.screenshot(path=str(OUT / "07-tools.png"), full_page=True)
        page.click('[data-action="duty-country"][data-id="japan"]')
        page.wait_for_selector("#dutyPrice")
        page.fill("#dutyPrice", "10000")
        print("duty japan:", page.inner_text("#dutyResult .big"), "|", page.inner_text("#dutyResult .duty-status"))
        page.click('[data-action="open-rates"]')
        page.wait_for_selector(".modal")
        page.screenshot(path=str(OUT / "08-rates-modal.png"))
        page.click('[data-action="save-rates"]')
        print("modal closed:", page.locator(".modal").count() == 0)

        # Essentials
        page.click('[data-action="tab"][data-tab="essentials"]')
        page.wait_for_selector(".emg-item")
        print("emergency rows:", page.locator(".emg-item").count(), "phrases:", page.locator(".phrase-card").count())
        page.screenshot(path=str(OUT / "09-essentials.png"))
        page.click('[data-action="phrase-lang"][data-lang="thailand"]')
        page.wait_for_selector(".phrase-card")
        page.evaluate("document.querySelector('#main').scrollTop = 700")
        page.wait_for_timeout(150)
        page.screenshot(path=str(OUT / "10-essentials-thai.png"))

        # Checklist
        page.click('[data-action="tab"][data-tab="checklist"]')
        page.wait_for_selector("#checkCount")
        print("checklist:", page.inner_text("#checkCount"))
        page.locator('.check-row').first.click()
        print("after check:", page.inner_text("#checkCount"))
        page.screenshot(path=str(OUT / "11-checklist.png"))

        # Saved
        page.click('[data-action="tab"][data-tab="saved"]')
        page.wait_for_selector(".settings-item")
        print("saved cards:", page.locator(".guide-card").count())
        page.screenshot(path=str(OUT / "12-saved.png"), full_page=True)

        # Korean language toggle
        page.click("#langBtn")
        page.wait_for_timeout(200)
        print("ko tab labels:", page.inner_text("#bottomnav").replace("\n", " "))
        page.click('[data-action="tab"][data-tab="guides"]')
        page.wait_for_timeout(200)
        page.screenshot(path=str(OUT / "13-guides-ko.png"))
        page.click('.guide-card')
        page.wait_for_selector("#articleView:not(.hidden) h1")
        print("ko article h1:", page.inner_text("#articleBody h1")[:70], "| ko-note:", page.locator(".ko-note").count())
        page.screenshot(path=str(OUT / "14-article-ko.png"))
        page.click("#articleBack")

        # direct fetch check of all guide files
        missing = page.evaluate("""async () => {
            const idx = await (await fetch('data/index.json')).json();
            const bad = [];
            for (const g of idx.guides) {
                const r = await fetch('data/guides/' + g.id + '.json');
                if (!r.ok) bad.push(g.id);
            }
            return bad;
        }""")
        print("missing guide files:", missing)

        # Dark scheme pass
        dctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, color_scheme="dark")
        dpage = dctx.new_page()
        dpage.on("pageerror", lambda e: errors.append(f"dark pageerror: {e}"))
        dpage.goto(base)
        dpage.add_style_tag(content="body, body *{font-family:'Liberation Sans','Noto Sans CJK KR',sans-serif !important}")
        dpage.wait_for_selector(".hero h2")
        dpage.screenshot(path=str(OUT / "15-dark-guides.png"))
        dpage.click('[data-action="tab"][data-tab="tools"]')
        dpage.wait_for_selector("#convResult .big")
        dpage.screenshot(path=str(OUT / "16-dark-tools.png"))
        dpage.click('[data-action="tab"][data-tab="guides"]')
        dpage.wait_for_selector(".guide-card")
        dpage.click(".guide-card")
        dpage.wait_for_selector("#articleView:not(.hidden) h1")
        dpage.screenshot(path=str(OUT / "17-dark-article.png"))
        dctx.close()

        browser.close()
    httpd.shutdown()
    print("ERRORS:", errors if errors else "none")


if __name__ == "__main__":
    main()
