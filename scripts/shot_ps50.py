"""Скриншот Псалома 50 и «Господи, помилуй» в утреннем правиле (1.6.4)."""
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
    page.get_by_text("Утреннее правило").first.click()
    page.get_by_text("Молитва 1 из").first.wait_for(timeout=30_000)

    # Псалом 50 — молитва 9 из 12
    page.get_by_label("Молитва 9").click()
    time.sleep(1.0)
    txt = page.locator(".pr-read").first.inner_text()
    print("PS50 START:", txt[:60])
    print("OK Наипаче:", "Наипаче омый" in txt, "| безвестная:", "безвестная и тайная премудрости" in txt,
          "| олтарь:", "на олтарь" in txt, "| сокрушен,", "сокрушен," in txt)
    page.screenshot(path="/tmp/ps50_rule.png")
    page.close()
    browser.close()

im = Image.open("/tmp/ps50_rule.png").convert("RGB")
im.resize((600, 1200), Image.LANCZOS).save("/tmp/ps50_rule_s.png", optimize=True)
print("ok")
