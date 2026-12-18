"""Скриншот-проверка креста на стартовом экране (онбординг, заставка) + шапка после онбординга."""
import asyncio
from playwright.async_api import async_playwright

URL = "http://127.0.0.1:3111/"

async def run():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        ctx = await browser.new_context(viewport={"width": 480, "height": 1000}, device_scale_factor=3)
        page = await ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)[:500]))

        await page.goto(URL, wait_until="networkidle", timeout=45000)
        await page.wait_for_timeout(1500)

        # Заставка онбординга целиком
        await page.screenshot(path="/tmp/cross-splash-full.png")

        # Крупно: фото-плашка с крестом
        banner = page.locator("div[aria-label*='храм']").first
        try:
            await banner.screenshot(path="/tmp/cross-splash-zoom.png")
            print("Баннер заставки: снят")
        except Exception as e:
            print("Баннер не найден:", str(e)[:200])

        # Пройти онбординг до Дома, чтобы снять шапку с крестом
        try:
            await page.get_by_text("Начать", exact=True).click(timeout=4000)
            await page.wait_for_timeout(600)
            await page.get_by_text("Только начинаю", exact=True).click(timeout=3000)
            await page.wait_for_timeout(600)
            await page.get_by_text("Утренняя и вечерняя молитва", exact=True).click(timeout=3000)
            await page.wait_for_timeout(400)
            await page.get_by_text("Далее", exact=True).click(timeout=3000)
            await page.wait_for_timeout(600)
            await page.get_by_text("Всё готово", exact=True).click(timeout=3000)
            await page.wait_for_timeout(1500)
            await page.screenshot(path="/tmp/cross-home-header.png")
            print("Дом после онбординга: снят")
        except Exception as e:
            print("Онбординг не пройден:", str(e)[:200])

        print("Ошибки страницы:", [e[:200] for e in errs] if errs else "нет")
        await browser.close()

asyncio.run(run())
