"""全量验收：108 页 3D 绘本。"""
import asyncio
import json
from pathlib import Path
from playwright.async_api import async_playwright

URL = "http://127.0.0.1:8765/index.html"
OUT = Path("D:/work_tools/WorkBuddy_work/36ji/36ji-storybook/outputs/qa")
OUT.mkdir(parents=True, exist_ok=True)


async def run():
    errors = []
    async with async_playwright() as pw:
        b = await pw.chromium.launch(channel="chrome", args=[
            "--use-gl=angle", "--enable-webgl", "--ignore-gpu-blocklist"])
        ctx = await b.new_context(viewport={"width": 1440, "height": 900})
        p = await ctx.new_page()
        p.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)
        p.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
        await p.goto(URL, wait_until="networkidle", timeout=90000)
        await p.wait_for_function("window.__BOOK__ && window.__UI__", timeout=90000)
        await p.wait_for_timeout(1500)

        pc = await p.evaluate("window.__BOOK__.pageCount")
        print("总页数:", pc)

        # 目录：36 计可跳转
        await p.click("#btn-catalog")
        await p.wait_for_timeout(400)
        items = await p.eval_on_selector_all(".catalog-item", "els=>els.length")
        ready = await p.eval_on_selector_all(".catalog-item.ready", "els=>els.length")
        print("目录计数量:", items, "可跳转:", ready)
        await p.screenshot(path=str(OUT / "full_catalog.png"))
        # 点击第20计（第58页）
        await p.eval_on_selector_all(".catalog-item", "els=>els[19].click()")
        await p.wait_for_timeout(2000)
        print("目录跳转后页索引:", await p.evaluate("window.__BOOK__.currentIdx"))
        await p.screenshot(path=str(OUT / "full_jump20.png"))

        # 抽样遍历不同计的页，检查场景构建无异常
        samples = [0, 6, 12, 30, 48, 60, 93, 105, 107]
        for idx in samples:
            await p.evaluate(f"window.__UI__.setPage({idx})")
            await p.wait_for_timeout(350)
            title = await p.eval_on_selector("#ui-title", "el=>el.textContent")
            body = await p.eval_on_selector("#ui-body", "el=>el.textContent.length")
            print(f"  page{idx+1}: 标题={title} 正文长度={body}")

        # 翻页边界：末页不能越界
        await p.evaluate("window.__UI__.setPage(107)")
        await p.wait_for_timeout(300)
        print("末页按钮禁用:", await p.eval_on_selector("#btn-next", "el=>el.disabled"))

        # 手机竖屏
        ctx2 = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        m = await ctx2.new_page()
        m.on("pageerror", lambda e: errors.append(f"mobile: {e}"))
        await m.goto(URL, wait_until="networkidle", timeout=90000)
        await m.wait_for_function("window.__BOOK__", timeout=90000)
        await m.wait_for_timeout(1000)
        await m.screenshot(path=str(OUT / "full_mobile.png"))

        await b.close()

    print("ERRORS", len(errors))
    for e in errors[:20]:
        print(" -", e)
    (OUT / "full_errors.json").write_text(json.dumps(errors, ensure_ascii=False, indent=2), encoding="utf-8")


asyncio.run(run())
