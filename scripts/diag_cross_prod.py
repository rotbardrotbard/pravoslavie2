"""Скриншот заставки онбординга с прода (проверка канонического креста)."""
import asyncio
from playwright.async_api import async_playwright

URL = "https://pravoslavie.vercel.app/"

async def run():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        ctx = await browser.new_context(viewport={"width": 480, "height": 1000}, device_scale_factor=3)
        page = await ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)[:300]))
        await page.goto(URL, wait_until="networkidle", timeout=60000)
        await page.wait_for_timeout(2000)
        banner = page.locator("div[aria-label*='храм']").first
        await banner.screenshot(path="/tmp/cross-prod-zoom.png")
        print("Баннер заставки (прод): снят")
        print("Ошибки:", [e[:200] for e in errs] if errs else "нет")
        await browser.close()

asyncio.run(run())
