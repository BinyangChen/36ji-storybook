"""Real-browser WebGL QA for the 36-stratagem 3D storybook."""
import asyncio
import json
import sys
from pathlib import Path
from playwright.async_api import async_playwright

URL = "http://127.0.0.1:8765/index.html"
OUT = Path("D:/work_tools/WorkBuddy_work/36ji/36ji-storybook/outputs/qa")
OUT.mkdir(parents=True, exist_ok=True)


async def run():
    errors = []
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(
            channel="chrome",
            args=["--use-gl=angle", "--enable-webgl", "--ignore-gpu-blocklist"],
        )
        # Desktop
        ctx = await browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
        page = await ctx.new_page()
        page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)
        page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
        await page.goto(URL, wait_until="networkidle", timeout=60000)
        await page.wait_for_function("window.__BOOK__ && window.__UI__", timeout=60000)
        await page.wait_for_timeout(1200)
        await page.screenshot(path=str(OUT / "desktop_p01.png"))

        pc = await page.evaluate("({count: window.__BOOK__.pageCount, cur: window.__BOOK__.currentIdx})")
        print("pageCount", pc)

        # Catalog
        await page.click("#btn-catalog")
        await page.wait_for_timeout(400)
        items = await page.eval_on_selector_all(".catalog-item", "els => els.length")
        ready = await page.eval_on_selector_all(".catalog-item.ready", "els => els.length")
        sets = await page.eval_on_selector_all(".catalog-set-head", "els => els.length")
        print("catalog items", items, "ready", ready, "sets", sets)
        await page.screenshot(path=str(OUT / "catalog_desktop.png"))

        # jump to stratagem 32 via catalog (last ready item)
        await page.eval_on_selector_all(".catalog-item.ready", "els => els[els.length-1].click()")
        await page.wait_for_timeout(2200)
        await page.evaluate("window.__BOOK__.setPageImmediate(8)")
        await page.wait_for_timeout(1000)
        await page.screenshot(path=str(OUT / "desktop_p09.png"))
        await page.click("#btn-catalog")  # close if still open
        await page.wait_for_timeout(200)
        await ctx.close()

        # Mobile portrait
        ctx2 = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        m = await ctx2.new_page()
        m.on("console", lambda msg: errors.append(f"mobile console.{msg.type}: {msg.text}") if msg.type == "error" else None)
        m.on("pageerror", lambda e: errors.append(f"mobile pageerror: {e}"))
        await m.goto(URL, wait_until="networkidle", timeout=60000)
        await m.wait_for_function("window.__BOOK__ && window.__UI__", timeout=60000)
        await m.wait_for_timeout(1000)
        await m.screenshot(path=str(OUT / "mobile_p01.png"))
        await m.click("#btn-catalog")
        await m.wait_for_timeout(400)
        await m.screenshot(path=str(OUT / "catalog_mobile.png"))
        await ctx2.close()

        await browser.close()

    print("ERRORS", len(errors))
    for e in errors[:30]:
        print(" -", e)
    (OUT / "errors.json").write_text(json.dumps(errors, ensure_ascii=False, indent=2), encoding="utf-8")


asyncio.run(run())
