"""E2E-проверка исправлений по баг-репорту тестировщика (1-9 prav.png)."""
import asyncio
from playwright.async_api import async_playwright

URL = "http://127.0.0.1:3111/"

async def run():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        ctx = await browser.new_context(viewport={"width": 420, "height": 900}, device_scale_factor=2)
        page = await ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)[:300]))
        await page.goto(URL, wait_until="networkidle", timeout=45000)
        await page.wait_for_timeout(1200)

        # ── 1. Онбординг: шаг 2 — рамки не двигают блоки ──
        await page.get_by_text("Начать", exact=True).click()
        await page.wait_for_timeout(300)
        await page.get_by_text("Только начинаю", exact=True).click()
        await page.wait_for_timeout(400)
        await page.screenshot(path="/tmp/fix-step2.png")
        h_before = await page.evaluate("document.querySelector('.orn-card-soft').getBoundingClientRect().height")
        await page.get_by_text("Чтение Писания", exact=True).click()
        await page.wait_for_timeout(250)
        h_after = await page.evaluate("document.querySelector('.orn-card-soft').getBoundingClientRect().height")
        print(f"[3] Высота блока при выборе: {h_before} -> {h_after} ({'ОК' if h_before == h_after else 'СДВИГ!'})")
        await page.get_by_text("Далее", exact=True).click()
        await page.wait_for_timeout(300)

        # ── 2. Дата крещения: будущая дата запрещена ──
        date_input = page.locator("input[type='date']")
        max_attr = await date_input.get_attribute("max")
        today = await page.evaluate("new Date().toISOString().slice(0,10)")
        print(f"[4] max у даты крещения: {max_attr} (сегодня {today}, {'ОК' if max_attr == today else 'ОШИБКА'})")
        await date_input.fill("2027-02-28")
        await page.wait_for_timeout(250)
        val = await date_input.input_value()
        print(f"[4] Ввод 2027-02-28 -> значение: {val} ({'ОК — зажато' if val <= today else 'ОШИБКА'})")
        await page.screenshot(path="/tmp/fix-step3-date.png")

        # ── 3. Завершение онбординга ──
        await page.get_by_text("Всё готово", exact=True).click()
        await page.wait_for_timeout(1000)

        # ── 4. Колокольчик: стейт меняется ──
        bell = page.locator("button[aria-label*='Уведомления'][aria-pressed]").first
        pressed_before = await bell.get_attribute("aria-pressed")
        await bell.click()
        await page.wait_for_timeout(600)
        pressed_after = await bell.get_attribute("aria-pressed")
        print(f"[2] Колокольчик aria-pressed: {pressed_before} -> {pressed_after} ({'ОК' if pressed_before != pressed_after else 'НЕ МЕНЯЕТСЯ'})")
        await page.screenshot(path="/tmp/fix-bell.png")
        await bell.click()
        await page.wait_for_timeout(500)

        # ── 5. Стих дня -> Сохранить -> Закладки ──
        save_btn = page.get_by_text("Сохранить", exact=True).first
        if await save_btn.count():
            await save_btn.click()
            await page.wait_for_timeout(400)
            saved = await page.get_by_text("Сохранено", exact=True).first.count()
            print(f"[9] Стих сохранён на Дому: {'ОК' if saved else 'ОШИБКА'}")
        await page.get_by_text("Библиотека", exact=True).first.click()
        await page.wait_for_timeout(600)
        await page.get_by_text("Закладки", exact=True).first.click()
        await page.wait_for_timeout(500)
        body = await page.inner_text("body")
        ok_verse = "Избранные стихи" in body
        print(f"[9] В закладках блок «Избранные стихи»: {'ОК' if ok_verse else 'ОШИБКА'}")
        await page.screenshot(path="/tmp/fix-bookmarks.png")

        # ── 6. Житие: кроп портрета ──
        await page.get_by_text("Жития", exact=True).first.click()
        await page.wait_for_timeout(400)
        first_life = page.locator("button", has_text="память").first
        await first_life.click()
        await page.wait_for_timeout(900)
        await page.screenshot(path="/tmp/fix-life-cover.png")
        await page.locator("button[aria-label='Закрыть читалку']").first.click()
        await page.wait_for_timeout(400)

        # ── 7. Правило: Назад + список ──
        await page.get_by_text("Молитва", exact=True).first.click()
        await page.wait_for_timeout(500)
        await page.get_by_text("Утреннее правило", exact=True).first.click()
        await page.wait_for_timeout(400)
        back_before = await page.get_by_text("Назад", exact=True).count()
        await page.get_by_text("Дальше", exact=True).first.click()
        await page.wait_for_timeout(300)
        back_after = await page.get_by_text("Назад", exact=True).count()
        print(f"[10] Кнопка «Назад»: до {back_before}, после «Дальше» {back_after} ({'ОК' if back_before == 0 and back_after == 1 else 'ПРОВЕРИТЬ'})")
        await page.get_by_text("Назад", exact=True).first.click()
        await page.wait_for_timeout(300)
        counter = await page.get_by_text("Молитва 1 из").count()
        print(f"[10] После «Назад» вернулись к молитве 1: {'ОК' if counter else 'ОШИБКА'}")
        await page.get_by_text("Все молитвы правила", exact=True).click()
        await page.wait_for_timeout(400)
        list_items = await page.locator("ol li button").count()
        print(f"[12] Список всех молитв: {list_items} пунктов ({'ОК' if list_items >= 5 else 'МАЛО'})")
        await page.screenshot(path="/tmp/fix-rule-list.png")
        await page.get_by_text("К правилу", exact=True).first.click()
        await page.wait_for_timeout(400)

        # ── 8. Ещё: подзаголовок, тёмная тема, версия, анкета ──
        await page.get_by_text("Ещё", exact=True).first.click()
        await page.wait_for_timeout(500)
        body = await page.inner_text("body")
        print(f"[8] Подзаголовок «Настройки и разделы»: {'ОК' if 'Настройки и разделы' in body else 'ОШИБКА'}")
        print(f"[—] Версия 1.6.0 внизу: {'ОК' if '1.6.0' in body else 'ОШИБКА'}")
        await page.get_by_text("Тёмная", exact=True).click()
        await page.wait_for_timeout(500)
        await page.screenshot(path="/tmp/fix-dark-more.png")
        await page.get_by_text("Анкета", exact=True).first.click()
        await page.wait_for_timeout(500)
        body = await page.inner_text("body")
        ok_exit = "Вернуться в приложение" in body
        print(f"[5] В анкете есть «Вернуться в приложение»: {'ОК' if ok_exit else 'ОШИБКА'}")
        await page.screenshot(path="/tmp/fix-survey-exit.png")
        await page.get_by_text("Вернуться в приложение", exact=True).click()
        await page.wait_for_timeout(600)
        body = await page.inner_text("body")
        print(f"[5] Выход из анкеты на Дом: {'ОК' if 'стих дня' in body.lower() or 'Молитвенное правило' in body else 'ОШИБКА'}")

        print("Ошибки страницы:", [e[:200] for e in errs] if errs else "нет")
        await browser.close()

asyncio.run(run())
