"""Проверка 1.6.8: серафим в шапке + избранное молитв."""
import time

from PIL import Image
from playwright.sync_api import sync_playwright

OUT = "/tmp/onb168"
import os
os.makedirs(OUT, exist_ok=True)

with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx = browser.new_context(
        viewport={"width": 390, "height": 844},
        device_scale_factor=2,
        locale="ru-RU",
        timezone_id="Europe/Moscow",
    )
    ctx.add_init_script('localStorage.setItem("pr.onboarded", "true");')
    page = ctx.new_page()
    page.goto("http://localhost:3000/", wait_until="domcontentloaded", timeout=120_000)
    page.get_by_text("Мир вам").first.wait_for(timeout=90_000)
    time.sleep(1.2)
    page.add_style_tag(content="nextjs-portal{display:none!important}")

    # 1. Серафим в шапке
    img = page.locator('header img[alt="Иконка приложения — серафим"]')
    print("1. header seraph visible:", img.is_visible())
    page.screenshot(path=f"{OUT}/1_header_light.png")

    # 2. Молитвослов → утреннее правило → закладка
    page.locator('[aria-label="Основная навигация"]').get_by_text("Молитва", exact=True).click()
    page.get_by_text("Утреннее правило").first.wait_for(timeout=30_000)
    time.sleep(0.5)
    page.get_by_text("Утреннее правило").first.click()
    page.get_by_text("Молитва 1 из").first.wait_for(timeout=15_000)
    time.sleep(0.6)
    btn = page.get_by_text("В избранное", exact=True)
    print("2. bookmark btn visible:", btn.is_visible())
    btn.click()
    page.get_by_text("Молитва сохранена").first.wait_for(timeout=10_000)
    print("3. toast OK")
    time.sleep(0.4)
    page.screenshot(path=f"{OUT}/3_prayer_saved.png")
    saved_now = page.get_by_text("В избранном", exact=True).is_visible()
    print("4. btn switched to 'В избранном':", saved_now)

    # вторая молитва правила — тоже сохраним
    page.get_by_text("Дальше", exact=True).click()
    time.sleep(0.5)
    page.get_by_text("В избранное", exact=True).click()
    page.get_by_text("Молитва сохранена").first.wait_for(timeout=10_000)
    time.sleep(0.3)

    # молитва по нужде
    page.get_by_text("К правилу", exact=True).click()
    time.sleep(0.5)
    page.get_by_text("Молитвы по нуждам", exact=True).click()
    time.sleep(0.5)
    page.locator("div.grid.grid-cols-2.gap-2 button").first.click()
    time.sleep(0.6)
    page.get_by_text("В избранное", exact=True).first.click()
    page.get_by_text("Молитва сохранена").first.wait_for(timeout=10_000)
    print("5. need prayer saved")

    ls = page.evaluate("""() => JSON.parse(localStorage.getItem('pr.bookmarks')||'[]').map(b=>b.kind+': '+b.title)""")
    print("6. bookmarks in LS:", ls)

    # 3. Слово → Закладки
    page.get_by_text("К молитвам", exact=True).click()
    time.sleep(0.4)
    page.locator('[aria-label="Основная навигация"]').get_by_text("Библиотека", exact=True).click()
    page.get_by_text("Библия, жития, отцы", exact=False).first.wait_for(timeout=30_000)
    time.sleep(0.5)
    page.locator("button", has_text="Закладки").first.click()
    time.sleep(0.8)
    prayer_label = page.get_by_text("Молитва ·", exact=False).count()
    print("7. prayer cards in bookmarks:", prayer_label)
    page.screenshot(path=f"{OUT}/7_bookmarks.png")

    # раскрытие текста молитвы
    page.locator("button", has_text="Молитва ·").first.click()
    time.sleep(0.6)
    page.screenshot(path=f"{OUT}/8_prayer_expanded.png")

    # 4. тёмная тема — шапка
    page.locator('[aria-label="Основная навигация"]').get_by_text("Ещё", exact=True).click()
    time.sleep(0.5)
    page.get_by_text("Тёмная", exact=True).first.click()
    time.sleep(0.6)
    page.locator('[aria-label="Основная навигация"]').get_by_text("Дом", exact=True).click()
    time.sleep(0.8)
    page.screenshot(path=f"{OUT}/9_header_dark.png")

    browser.close()

# кадры шапки
for n in ["1_header_light", "9_header_dark"]:
    im = Image.open(f"{OUT}/{n}.png").convert("RGB")
    im.crop((0, 0, im.width, 200)).save(f"{OUT}/{n}_crop.png", optimize=True)
print("ok")
