"""Живая проверка 1.6.7 на проде: онбординг опционален."""
import time

from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx = browser.new_context(
        viewport={"width": 390, "height": 844},
        device_scale_factor=2,
        locale="ru-RU",
        timezone_id="Europe/Moscow",
    )
    page = ctx.new_page()
    page.goto("https://pravoslavie.vercel.app/", wait_until="domcontentloaded", timeout=120_000)
    page.get_by_text("Православные").first.wait_for(timeout=90_000)
    time.sleep(1.5)

    skip = page.get_by_text("Пропустить знакомство")
    print("1. prod splash skip visible:", skip.is_visible())
    page.screenshot(path="/tmp/prod_skip_splash.png")

    skip.click()
    page.get_by_text("Знакомство пропустили").first.wait_for(timeout=15_000)
    print("2. skip -> toast OK")
    time.sleep(0.5)
    page.screenshot(path="/tmp/prod_skip_home.png")

    ls = page.evaluate("""() => ({
        onboarded: localStorage.getItem('pr.onboarded'),
        level: localStorage.getItem('pr.level'),
        geo: localStorage.getItem('pr.geo'),
    })""")
    print("3. localStorage:", ls)

    page.reload(wait_until="domcontentloaded")
    page.get_by_text("Мир вам").first.wait_for(timeout=60_000)
    time.sleep(1.0)
    splash = page.get_by_text("Ваш православный ежедневник").count()
    print("4. after reload: splash gone:", splash == 0)

    browser.close()
print("ok")
