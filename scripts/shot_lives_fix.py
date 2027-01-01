"""Скриншоты раздела Жития после правки вёрстки (без кропа портретов)."""
import time

from PIL import Image
from playwright.sync_api import sync_playwright

BASE = "http://localhost:3000/"


def shot_lives(ctx, out_prefix: str):
    page = ctx.new_page()
    page.goto(BASE, wait_until="domcontentloaded", timeout=120_000)
    page.get_by_text("Мир вам").first.wait_for(timeout=90_000)
    page.add_style_tag(content=(
        "nextjs-portal{display:none!important}"
    ))
    time.sleep(1.0)

    # Библиотека → Жития
    page.locator('[aria-label="Основная навигация"]').get_by_text(
        "Библиотека", exact=True
    ).click()
    page.get_by_text("Библия", exact=True).first.wait_for(timeout=30_000)
    page.get_by_role("tab", name="Жития").first.click()
    page.get_by_text("Жития святых").first.wait_for(timeout=30_000)
    time.sleep(1.5)
    page.screenshot(path=f"/tmp/lives_{out_prefix}_list.png")

    # Открыть первое житие
    page.locator("button", has_text="Николай").first.click()
    page.get_by_text("Память", exact=True).first.wait_for(timeout=30_000)
    time.sleep(1.5)
    page.screenshot(path=f"/tmp/lives_{out_prefix}_reader.png")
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
    shot_lives(ctx, "light")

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
    shot_lives(ctx2, "dark")
    browser.close()

for f in ("lives_light_list", "lives_light_reader", "lives_dark_list", "lives_dark_reader"):
    im = Image.open(f"/tmp/{f}.png").convert("RGB")
    im = im.resize((600, 1200), Image.LANCZOS)
    im.save(f"/tmp/{f}_s.png", optimize=True)
    print(f, im.size)
