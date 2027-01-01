"""Проверка 1.6.7: онбординг опционален.

Сценарии:
1. Свежий localStorage → заставка со ссылкой «Пропустить знакомство».
2. Клик «Пропустить знакомство» → Дом + тост + localStorage с дефолтами.
3. Перезагрузка → сразу Дом (без онбординга).
4. «Начать» → шаг 1 → в строке прогресса «Пропустить» → клик → Дом.
5. Повторная анкета из «Ещё» — без «Пропустить», есть «Вернуться» и крестик.
"""
import time

from PIL import Image
from playwright.sync_api import sync_playwright

OUT = "/tmp/onb"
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
    page = ctx.new_page()

    # ── 1. Свежий пользователь: заставка ──
    page.goto("http://localhost:3000/", wait_until="domcontentloaded", timeout=120_000)
    page.get_by_text("Православные").first.wait_for(timeout=90_000)
    time.sleep(1.5)
    skip_splash = page.get_by_text("Пропустить знакомство")
    print("1. splash skip visible:", skip_splash.is_visible())
    page.screenshot(path=f"{OUT}/1_splash.png")

    # ── 2. Пропуск с заставки ──
    skip_splash.click()
    page.get_by_text("Знакомство пропустили").first.wait_for(timeout=15_000)
    time.sleep(0.6)
    page.screenshot(path=f"{OUT}/2_after_skip_toast.png")
    ls = page.evaluate("""() => ({
        onboarded: localStorage.getItem('pr.onboarded'),
        level: localStorage.getItem('pr.level'),
        interests: localStorage.getItem('pr.interests'),
        profile: localStorage.getItem('pr.profile'),
        geo: localStorage.getItem('pr.geo'),
        notif: localStorage.getItem('pr.notif'),
    })""")
    print("2. localStorage:", ls)
    page.screenshot(path=f"{OUT}/2_home.png")

    # ── 3. Перезагрузка → сразу Дом ──
    page.reload(wait_until="domcontentloaded")
    page.get_by_text("Мир вам").first.wait_for(timeout=60_000)
    time.sleep(1.0)
    onboarding_visible = page.get_by_text("Как давно вы в вере?").count() > 0
    splash_visible = page.get_by_text("Ваш православный ежедневник").count() > 0
    print("3. after reload: onboarding screens visible:", onboarding_visible, splash_visible)

    # ── 4. Повторная анкета из «Ещё»: там пропуска быть не должно ──
    page.locator('[aria-label="Основная навигация"]').get_by_text("Ещё", exact=True).click()
    page.get_by_text("Настройки и разделы").first.wait_for(timeout=30_000)
    # найдём кнопку анкеты
    survey_btn = page.get_by_text("Анкета", exact=True).first
    survey_btn.click()
    time.sleep(1.2)
    back_visible = page.get_by_text("Вернуться в приложение").is_visible()
    skip_in_survey = page.get_by_text("Пропустить знакомство").count()
    print("4. re-survey: back button:", back_visible, "| skip links:", skip_in_survey)
    page.screenshot(path=f"{OUT}/4_resurvey.png")
    # выходим из анкеты
    page.get_by_text("Вернуться в приложение").click()
    time.sleep(0.8)

    page.close()

    # ── 5. «Начать» → шаг 1 → «Пропустить» в строке прогресса ──
    ctx2 = browser.new_context(
        viewport={"width": 390, "height": 844},
        device_scale_factor=2,
        locale="ru-RU",
        timezone_id="Europe/Moscow",
    )
    page2 = ctx2.new_page()
    page2.goto("http://localhost:3000/", wait_until="domcontentloaded", timeout=120_000)
    page2.get_by_text("Православные").first.wait_for(timeout=90_000)
    time.sleep(1.2)
    page2.get_by_text("Начать", exact=True).click()
    time.sleep(0.8)
    skip_row = page2.get_by_text("Пропустить", exact=True)
    print("5. step1 skip in progress row:", skip_row.is_visible())
    page2.screenshot(path=f"{OUT}/5_step1_skip.png")
    skip_row.click()
    page2.get_by_text("Знакомство пропустили").first.wait_for(timeout=15_000)
    print("5. skipped from step 1 -> home OK")
    page2.screenshot(path=f"{OUT}/5_home_after_skip.png")

    browser.close()

# кадры для просмотра
for name, crop in [
    ("1_splash", (0, 0, 780, 1200)),
    ("5_step1_skip", (0, 0, 780, 500)),
]:
    im = Image.open(f"{OUT}/{name}.png").convert("RGB")
    w, h = im.size
    im.crop((0, 0, w, min(h, crop[3]))).save(f"{OUT}/{name}_crop.png", optimize=True)
print("ok")
