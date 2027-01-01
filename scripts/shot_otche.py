"""Скриншот «Отче наш» в утреннем правиле (полный текст со славословием)."""
import time

from PIL import Image
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx = browser.new_context(
        viewport={"width": 600, "height": 1200},
        device_scale_factor=2,
        locale="ru-RU",
        timezone_id="Europe/Moscow",
    )
    ctx.add_init_script('localStorage.setItem("pr.onboarded", "true");')
    page = ctx.new_page()
    page.goto("http://localhost:3000/", wait_until="domcontentloaded", timeout=120_000)
    page.get_by_text("Мир вам").first.wait_for(timeout=90_000)
    page.add_style_tag(content="nextjs-portal{display:none!important}")

    page.locator('[aria-label="Основная навигация"]').get_by_text("Молитва", exact=True).click()
    page.get_by_text("Утреннее правило").first.wait_for(timeout=30_000)
    time.sleep(1.0)
    page.get_by_text("Утреннее правило").first.click()
    page.get_by_text("Молитва 1 из").first.wait_for(timeout=30_000)

    # Отче наш — молитва 7 из 11 (индекс 6)
    page.get_by_label("Молитва 7").click()
    time.sleep(1.2)
    txt = page.locator(".pr-read").first.inner_text()
    print("TEXT START:", txt[:80])
    print("HAS DOXOLOGY:", "Яко Твое есть Царство" in txt, "| HAS AMEN:", "Аминь" in txt)
    page.screenshot(path="/tmp/otche_rule.png")
    page.close()
    browser.close()

im = Image.open("/tmp/otche_rule.png").convert("RGB")
im.resize((600, 1200), Image.LANCZOS).save("/tmp/otche_rule_s.png", optimize=True)
print("ok")
