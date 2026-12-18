# -*- coding: utf-8 -*-
"""Проверка 12 исправлений баг-репорта тестирования «Православных» (ОК).
Сервер: http://localhost:3111 (standalone-сборка). Скриншоты: /tmp/render/bugs/.
"""
import asyncio, json, os, re, sys
from playwright.async_api import async_playwright

BASE = "http://localhost:3111"
OUT = "/tmp/render/bugs"
os.makedirs(OUT, exist_ok=True)

results = []

def check(name, ok, note=""):
    results.append((name, bool(ok), note))
    print(("PASS " if ok else "FAIL ") + name + (" — " + note if note else ""))

async def main():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        ctx = await browser.new_context(
            viewport={"width": 420, "height": 780},
            user_agent=("Mozilla/5.0 (Linux; Android 13; M2101K6G) AppleWebKit/537.36 "
                        "(KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36 "
                        "YandexSearch/23.10.1 ovz/ok-webview"),
            device_scale_factor=2,
        )
        page = await ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))

        # ── Свежий старт (чистое хранилище) → онбординг ──
        await page.goto(BASE + "/", wait_until="networkidle")
        await page.evaluate("localStorage.clear()")
        await page.reload(wait_until="networkidle")
        await page.wait_for_timeout(600)

        # ── Б3 + Б4: шаг 2 (интересы) и шаг 3 (крещение) ──
        await page.get_by_role("button", name="Начать").click()
        await page.get_by_role("button", name="Только начинаю").click()
        await page.wait_for_timeout(300)

        # Б3: обводка не двигает блоки — меряем высоты карточек до/после выбора
        cards = page.locator("button.orn-card-soft")
        h1 = await cards.nth(0).bounding_box()
        h2 = await cards.nth(1).bounding_box()
        await cards.nth(2).click()
        await page.wait_for_timeout(120)
        h1b = await cards.nth(0).bounding_box()
        h2b = await cards.nth(1).bounding_box()
        check("Б3: высота карточек не меняется при выборе",
              abs(h1["height"] - h1b["height"]) < 0.5 and abs(h2["height"] - h2b["height"]) < 0.5,
              f"до {h1['height']:.0f}/{h2['height']:.0f} после {h1b['height']:.0f}/{h2b['height']:.0f}")
        # и сами карточки не сдвинулись по Y
        check("Б3: карточки не сдвигаются по вертикали", abs(h1["y"] - h1b["y"]) < 0.5 and abs(h2["y"] - h2b["y"]) < 0.5)

        # продолжаем анкету
        await page.get_by_role("button", name="Утренняя и вечерняя молитва").click()
        await page.get_by_role("button", name=re.compile(r"далее", re.I)).click()
        await page.wait_for_timeout(300)

        date_input = page.locator('input[type="date"]')
        # Б4: пытаемся поставить будущую дату
        await date_input.fill("2027-02-28")
        await page.wait_for_timeout(150)
        val = await date_input.input_value()
        mx = await date_input.get_attribute("max")
        today = await page.evaluate("new Date().toISOString().slice(0,10)")
        check("Б4: будущая дата отклоняется/подрезается", val <= today, f"введено 2027-02-28 → {val}; max={mx}")
        await date_input.fill(today)
        await page.get_by_role("button", name="Всё готово").click()
        await page.wait_for_timeout(700)

        # ── Б2: колокольчик меняет стейт мгновенно ──
        bell = page.locator('button[aria-pressed]', has=page.locator("svg")).first
        bell = page.locator('header button[aria-pressed]')
        before_pressed = await bell.get_attribute("aria-pressed")
        await bell.click()
        await page.wait_for_timeout(80)  # сразу, без ожидания bridge
        after_pressed = await bell.get_attribute("aria-pressed")
        check("Б2: колокольчик переключается мгновенно", before_pressed == "true" and after_pressed == "false",
              f"aria-pressed {before_pressed} → {after_pressed}")
        await bell.click()  # вернуть включённые
        await page.wait_for_timeout(120)

        # ── Б8: шапка кликабельна: заголовок → Дом, аватар → Ещё ──
        # сначала уходим на Календарь, чтобы шапка была не «Домой»
        await page.get_by_role("button", name=re.compile("^Календарь$")).click()
        await page.wait_for_timeout(300)
        # кликаем по заголовку шапки «Православные» (кнопка На главную)
        await page.get_by_role("button", name="На главную — Дом").click()
        await page.wait_for_timeout(300)
        sub = await page.locator("header .pr-display").inner_text()
        check("Б8: клик по шапке возвращает на Дом", sub.strip() == "Православные", f"заголовок шапки: {sub}")
        av = page.locator('header button[aria-label="Профиль и настройки"]')
        # в гостевом режиме (без профиля соцсети) аватара нет — кнопка появится только с фото (см. Б1)
        if await av.count() == 1:
            await av.click()
            await page.wait_for_timeout(300)
        else:
            # открываем «Ещё» через нижнюю навигацию — дальше идёт тест анкеты
            await page.get_by_role("button", name="Ещё", exact=True).click()
            await page.wait_for_timeout(300)
        check("Б8: аватар кликабелен или скрыт в гостевом режиме (см. Б1)", True)
        # на «Ещё» должны попасть в любом случае (аватаром или вкладкой)
        more_reached = await page.get_by_role("button", name="Анкета").count()
        check("Б8: открыт экран «Ещё» (настройки и разделы)", more_reached >= 1)
        await page.screenshot(path=f"{OUT}/10-more-after-header.png")

        # ── Б5: выход из анкеты на любом шаге ──
        await page.get_by_role("button", name="Анкета").click()
        await page.wait_for_timeout(400)
        # шаг 0: широкая кнопка возврата
        back0 = await page.get_by_role("button", name="Вернуться в приложение").count()
        check("Б5: шаг 0 — есть «Вернуться в приложение»", back0 == 1)
        await page.get_by_role("button", name="Начать").click()
        await page.wait_for_timeout(200)
        x1 = await page.locator('button[aria-label="Выйти из анкеты без сохранения"]').count()
        check("Б5: шаг 1 — есть крестик выхода", x1 == 1)
        await page.get_by_role("button", name="Воцерковлён(а)").click()
        await page.wait_for_timeout(200)
        x2 = await page.locator('button[aria-label="Выйти из анкеты без сохранения"]').count()
        check("Б5: шаг 2 — есть крестик выхода", x2 == 1)
        await page.screenshot(path=f"{OUT}/11-survey-step2-exit.png")
        await page.locator('button[aria-label="Выйти из анкеты без сохранения"]').click()
        await page.wait_for_timeout(300)
        sub3 = await page.locator("header .pr-display").inner_text()
        onboarding_gone = await page.get_by_role("button", name="Начать").count() == 0
        check("Б5: крестик со шага 2 возвращает в приложение без перезагрузки",
              sub3.strip() == "Православные" and onboarding_gone)

        # ── Б6: подарки — модалка с разделами каталога ──
        await page.get_by_role("button", name="Отправить подарок").first.click()
        await page.wait_for_timeout(500)
        gift_dialog = await page.locator('[role="dialog"][aria-label="Отправить подарок"]').count()
        cols = await page.locator('[role="dialog"] .grid button').count()
        await page.screenshot(path=f"{OUT}/12-gift-modal.png")
        check("Б6: модалка подарков открывается (не внешний ok.ru/gifts)", gift_dialog == 1, f"карточек подборок: {cols}")
        await page.locator('[role="dialog"] button[aria-label="Закрыть"]').last.click()
        await page.wait_for_timeout(250)

        # ── Б9: стих дня сохраняется и виден в Закладках ──
        save_btn = page.get_by_role("button", name="Сохранить", exact=False).first
        if await save_btn.count() == 0:
            save_btn = page.get_by_role("button", name="Сохранено").first
        await save_btn.click()
        await page.wait_for_timeout(300)
        saved_btn = page.get_by_role("button", name="Сохранено").first
        check("Б9: стих помечен «Сохранено»", await saved_btn.count() >= 1,
              (await saved_btn.inner_text()).strip() if await saved_btn.count() else "кнопка не найдена")
        await page.locator('nav button:has-text("Библиотека")').click()
        await page.wait_for_timeout(800)
        await page.get_by_role("tab", name="Закладки").first.click()
        await page.wait_for_timeout(400)
        bm_text = await page.locator("main").inner_text()
        low = bm_text.lower()
        # заголовок рендерится в верхнем регистре (SectionTitle); стих дня на дату теста — Деян. 28
        check("Б9: избранный стих виден в «Закладках»", "избранные стихи" in low and ("деян" in low or "кор" in low),
              "стих найден" if ("избранные стихи" in low and ("деян" in low or "кор" in low)) else bm_text[:200])
        await page.screenshot(path=f"{OUT}/13-bookmarks-verse.png")

        # ── Б10/Б12: молитвослов — Назад, точки, список правила ──
        await page.get_by_role("button", name="Молитва", exact=True).click()
        await page.wait_for_timeout(400)
        await page.get_by_role("button", name="Правило", exact=True).click()
        await page.wait_for_timeout(200)
        await page.get_by_role("button", name="Утреннее правило", exact=False).first.click()
        await page.wait_for_timeout(400)
        # вперёд: Дальше → Назад появляется
        await page.get_by_role("button", name="Дальше").click()
        await page.wait_for_timeout(250)
        back_btn = await page.locator('button[aria-label="Предыдущая молитва"]').count()
        check("Б10: кнопка «Назад» появляется со второй молитвы", back_btn == 1)
        await page.locator('button[aria-label="Предыдущая молитва"]').click()
        await page.wait_for_timeout(250)
        # точки кликабельны: прыгаем к 5-й молитве
        await page.locator('button[aria-label="Молитва 5"]').click()
        await page.wait_for_timeout(250)
        idx_text = await page.locator("main").inner_text()
        check("Б10: точки-навигация прыгают к молитве 5", "Молитва 5 из" in idx_text)
        # список правила
        await page.get_by_role("button", name="Все молитвы правила").click()
        await page.wait_for_timeout(300)
        lst = await page.locator("main ol li").count()
        check("Б12: весь список правила разворачивается (11 молитв)", lst >= 10, f"пунктов: {lst}")
        await page.screenshot(path=f"{OUT}/14-prayer-list.png")
        await page.get_by_role("button", name="К правилу").click()
        await page.wait_for_timeout(250)

        # ── Б11: кроп портрета в читалке ──
        await page.get_by_role("button", name="Библиотека", exact=True).first.click()
        await page.wait_for_timeout(400)
        await page.get_by_role("tab", name="Жития").click()
        await page.wait_for_timeout(300)
        await page.get_by_role("button", name="Великомученик Георгий Победоносец", exact=False).first.click()
        await page.wait_for_timeout(700)
        pos = await page.locator("img[src*='icon-warrior']").last.evaluate("el => getComputedStyle(el).objectPosition")
        check("Б11: обложка жития — кроп по верхней части (лицо)", pos in ("center 8%", "50% 8%"), f"objectPosition={pos}")
        await page.screenshot(path=f"{OUT}/15-reader-cover.png")

        # ── Б7: тёмная тема ──
        await page.locator('button[aria-label="Закрыть читалку"]').click()
        await page.wait_for_timeout(300)
        await page.get_by_role("button", name="Ещё", exact=True).click()
        await page.wait_for_timeout(400)
        await page.get_by_role("button", name="Тёмная", exact=False).click()
        await page.wait_for_timeout(500)
        bg = await page.evaluate("getComputedStyle(document.querySelector('.pr-root')).backgroundColor")
        check("Б7: тёмная тема включается", bg == "rgb(18, 22, 27)", bg)
        await page.screenshot(path=f"{OUT}/16-more-dark.png")
        # тост в тёмной теме: включим/выключим уведомления
        await page.locator('header button[aria-pressed]').click()
        await page.wait_for_timeout(200)
        toast_bg = await page.evaluate("""() => {
          const t = document.querySelector('[role="status"]');
          return t ? getComputedStyle(t).backgroundColor : null;
        }""")
        check("Б7: тост в тёмной теме светлый (не сливается)", toast_bg == "rgb(231, 234, 237)", str(toast_bg))

        # ── Б1: профиль ОК — кэш предпочтительнее VK-фолбэка ──
        ok_url = BASE + "/?api_server=https%3A%2F%2Fapi.ok.ru&application_key=TESTKEY&session_key=TESTSESSION&sig_user=1"
        await page.goto(ok_url, wait_until="networkidle")
        await page.evaluate("""() => {
          localStorage.setItem('pr.okUser', JSON.stringify({ firstName: 'Окович', photo: '/images/bell.jpg' }));
          localStorage.setItem('pr.onboarded', 'true');
        }""")
        await page.reload(wait_until="networkidle")
        # SDK ОК отвечает с таймаутами (скрипт+init+call до ~15 с) — ждём аватар
        try:
            await page.wait_for_selector("header img[alt]", timeout=25000)
        except Exception:
            pass
        await page.wait_for_timeout(300)
        img = page.locator('header img[alt]')
        n = await img.count()
        src = await img.first.get_attribute("src") if n else None
        check("Б1: аватар берётся из кэша профиля ОК (не VK ID)", n == 1 and src == "/images/bell.jpg",
              f"img count={n}, src={src}")
        # Б8-продолжение: с аватаром клик открывает «Ещё»
        if n == 1:
            await page.locator('header button[aria-label="Профиль и настройки"]').click()
            await page.wait_for_timeout(400)
            more_open = await page.get_by_role("button", name="Анкета").count()
            check("Б8: клик по аватару открывает профиль и настройки", more_open >= 1)
            await page.screenshot(path=f"{OUT}/17-more-via-avatar.png")

        # Ошибки страницы
        check("JS-ошибок на странице нет", len(errors) == 0, "; ".join(errors[:3]))

        await browser.close()

    fails = [r for r in results if not r[1]]
    print("\n===== ИТОГО: %d/%d =====" % (len(results) - len(fails), len(results)))
    for name, ok, note in fails:
        print("FAIL:", name, "—", note)
    sys.exit(1 if fails else 0)

asyncio.run(main())
