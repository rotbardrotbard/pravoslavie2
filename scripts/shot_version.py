"""Проверка версии 1.6.2 в футере экрана «Ещё»."""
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
    page.locator('[aria-label="Основная навигация"]').get_by_text("Ещё", exact=True).click()
    page.get_by_text("Настройки и разделы").first.wait_for(timeout=30_000)
    ver = page.get_by_text("версия 1.6").first.inner_text()
    print("FOOTER:", ver)
    time.sleep(0.8)
    page.screenshot(path="/tmp/v162_more_footer.png")
    page.close()
    browser.close()

im = Image.open("/tmp/v162_more_footer.png").convert("RGB")
im.crop((0, 300, 1200, 700)).save("/tmp/v162_more_footer_crop.png", optimize=True)
print("ok")
