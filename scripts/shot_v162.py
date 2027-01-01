"""Скриншоты 1.6.2: без аватара, без подарков, жития с обтеканием текста."""
import time

from PIL import Image
from playwright.sync_api import sync_playwright

BASE = "http://localhost:3000/"


def hide_portal(page):
    page.add_style_tag(content="nextjs-portal{display:none!important}")


def shot_all(ctx, tag: str):
    page = ctx.new_page()
    page.goto(BASE, wait_until="domcontentloaded", timeout=120_000)
    page.get_by_text("Мир вам").first.wait_for(timeout=90_000)
    hide_portal(page)
    time.sleep(1.2)
    page.screenshot(path=f"/tmp/v162_{tag}_home.png")

    # «Ещё»
    page.locator('[aria-label="Основная навигация"]').get_by_text(
        "Ещё", exact=True
    ).click()
    page.get_by_text("Настройки и разделы").first.wait_for(timeout=30_000)
    time.sleep(1.0)
    page.screenshot(path=f"/tmp/v162_{tag}_more.png")

    # Библиотека → Жития → читалка
    page.locator('[aria-label="Основная навигация"]').get_by_text(
        "Библиотека", exact=True
    ).click()
    page.get_by_role("tab", name="Жития").first.click()
    page.get_by_text("Жития святых").first.wait_for(timeout=30_000)
    time.sleep(1.5)
    page.screenshot(path=f"/tmp/v162_{tag}_list.png")

    page.locator("button", has_text="Николай").first.click()
    page.get_by_text("Память", exact=True).first.wait_for(timeout=30_000)
    time.sleep(1.5)
    page.screenshot(path=f"/tmp/v162_{tag}_reader.png")
    page.close()


with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx = browser.new_context(
        viewport={"width": 600, "height": 1200},
        device_scale_factor=2,
        locale="ru-RU",
        timezone_id="Europe/Moscow",
    )
    ctx.add_init_script('localStorage.setItem("pr.onboarded", "true");')
    shot_all(ctx, "light")

    ctx2 = browser.new_context(
        viewport={"width": 600, "height": 1200},
        device_scale_factor=2,
        locale="ru-RU",
        timezone_id="Europe/Moscow",
    )
    ctx2.add_init_script(
        'localStorage.setItem("pr.onboarded", "true");'
        'localStorage.setItem("pr.theme", JSON.stringify("dark"));'
    )
    shot_all(ctx2, "dark")
    browser.close()

for f in ("v162_light_home", "v162_light_more", "v162_light_list", "v162_light_reader",
          "v162_dark_home", "v162_dark_more", "v162_dark_list", "v162_dark_reader"):
    im = Image.open(f"/tmp/{f}.png").convert("RGB")
    im = im.resize((600, 1200), Image.LANCZOS)
    im.save(f"/tmp/{f}_s.png", optimize=True)
    print(f, im.size)
