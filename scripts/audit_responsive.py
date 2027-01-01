# -*- coding: utf-8 -*-
"""Аудит отображения на всех разрешениях (задача: скрины IMG_1576/1577).

Проверки на матрице вьюпортов (мелкие/средние/крупные телефоны, планшет, веб):
  1) горизонтальное переполнение документа (scrollWidth > clientWidth);
  2) элементы, вылезающие за правый/левый край экрана;
  3) поле «Дата крещения»: не выходит за карточку + применился фикс appearance;
  4) «клавиатура»: сжатый вьюпорт (как на Android с interactive-widget=
     resizes-content) — кнопка «Всё готово» достигается скроллом;
  5) главные экраны приложения на каждом разрешении (светлая + тёмная тема);
  6) скриншоты ключевых состояний в /tmp/audit/.
"""
import json
import os
import sys
import time

from playwright.sync_api import sync_playwright

BASE = "http://localhost:3000/"
OUT = "/tmp/audit"
os.makedirs(OUT, exist_ok=True)

VIEWPORTS = [
    (320, 568, "320x568-se1"),
    (360, 640, "360x640-android"),
    (390, 844, "390x844-iphone"),
    (412, 915, "412x915-pixel"),
    (430, 932, "430x932-promax"),
    (768, 1024, "768x1024-tablet"),
    (1280, 800, "1280x800-web"),
]

SHOT_PLAN = {  # что сохранить на просмотр
    (320, 568): ["step0", "step3"],
    (390, 844): ["step0", "step3", "kbd"],
    (430, 932): ["step3"],
}

OVERFLOW_JS = """() => {
  const se = document.scrollingElement || document.documentElement;
  const offenders = [];
  const vw = window.innerWidth;
  const inHScroller = (el) => {
    for (let a = el.parentElement, i = 0; a && i < 5; a = a.parentElement, i++) {
      const s = getComputedStyle(a);
      if (/(auto|scroll)/.test(s.overflowX)) return true;
    }
    return false;
  };
  document.querySelectorAll('body *').forEach(el => {
    const r = el.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) return;
    const cs = getComputedStyle(el);
    if (cs.position === 'fixed' || cs.position === 'absolute') return;
    if (el.tagName === 'HTML' || el.tagName === 'BODY') return;
    /* чипы внутри намеренного горизонтального скроллера (overflow-x:auto)
       выходят за край контейнера — это не баг, документ не скроллится */
    if (r.right > vw + 1 && inHScroller(el)) return;
    if (r.right > vw + 1 || r.left < -1) {
      const cls = (el.className && typeof el.className === 'string')
        ? el.className.slice(0, 60) : '';
      offenders.push(`${el.tagName.toLowerCase()}.${cls} left=${Math.round(r.left)} right=${Math.round(r.right)}`);
    }
  });
  return { sw: se.scrollWidth, cw: se.clientWidth, offenders: offenders.slice(0, 6) };
}"""

DATE_JS = """() => {
  const inp = document.querySelector('input[type="date"]');
  if (!inp) return null;
  const card = inp.closest('.orn-card');
  const ir = inp.getBoundingClientRect();
  const cr = card ? card.getBoundingClientRect() : null;
  const cs = getComputedStyle(inp);
  return {
    inside: cr ? (ir.right <= cr.right - 1 && ir.left >= cr.left + 1) : null,
    inputRight: Math.round(ir.right), cardRight: cr ? Math.round(cr.right) : null,
    appearance: cs.webkitAppearance || cs.appearance,
    minWidth: cs.minWidth, display: cs.display,
  };
}"""

BUTTON_JS = """() => {
  const btns = [...document.querySelectorAll('button')];
  const b = btns.find(x => x.textContent && x.textContent.includes('Всё готово'));
  if (!b) return null;
  b.scrollIntoView({ block: 'end' });
  const r = b.getBoundingClientRect();
  /* допуск 2px: scrollIntoView выравнивает по краю вьюпорта, дробные
     пиксели (420.4 при vh=420) не считаем невидимостью */
  const visible = Math.round(r.top) >= 0 && Math.round(r.bottom) <= window.innerHeight + 2;
  return { visible, top: Math.round(r.top), bottom: Math.round(r.bottom), vh: window.innerHeight };
}"""


def flow_onboarding(page, w, h, tag, shots, report):
    page.goto(BASE, wait_until="domcontentloaded", timeout=120_000)
    page.add_style_tag(content="nextjs-portal{display:none!important}")
    page.get_by_role("button", name="Начать").first.wait_for(timeout=90_000)
    time.sleep(0.8)

    # шаг 0 (заставка)
    rep = page.evaluate(OVERFLOW_JS)
    report[f"{tag} step0"] = rep
    if (w, h) in SHOT_PLAN and "step0" in SHOT_PLAN[(w, h)]:
        page.screenshot(path=f"{OUT}/{tag}_step0.png")

    page.get_by_role("button", name="Начать").first.click()
    time.sleep(0.5)
    page.get_by_role("button", name="Только начинаю").first.click()
    time.sleep(0.5)
    page.get_by_role("button", name="Утренняя и вечерняя молитва").first.click()
    time.sleep(0.3)
    page.get_by_role("button", name="Далее").first.click()
    page.get_by_label("Имя при крещении").first.wait_for(timeout=30_000)
    time.sleep(0.6)

    # шаг 3 (форма) — переполнение + поле даты
    report[f"{tag} step3"] = page.evaluate(OVERFLOW_JS)
    report[f"{tag} datefield"] = page.evaluate(DATE_JS)
    if (w, h) in SHOT_PLAN and "step3" in SHOT_PLAN[(w, h)]:
        page.screenshot(path=f"{OUT}/{tag}_step3.png")

    # «клавиатура»: Android с resizes-content сжимает вьюпорт до ~ половины
    if (w, h) in SHOT_PLAN and "kbd" in SHOT_PLAN[(w, h)]:
        page.get_by_label("Имя при крещении").first.focus()
        time.sleep(0.5)
        page.set_viewport_size({"width": w, "height": 420})
        time.sleep(0.8)
        report[f"{tag} kbd420"] = page.evaluate(BUTTON_JS)
        report[f"{tag} kbd420_overflow"] = page.evaluate(OVERFLOW_JS)
        page.screenshot(path=f"{OUT}/{tag}_kbd.png")
        page.set_viewport_size({"width": w, "height": h})
        time.sleep(0.4)

    page.close()


def flow_app(page, w, h, tag, report, theme="light"):
    page.goto(BASE, wait_until="domcontentloaded", timeout=120_000)
    page.add_style_tag(content="nextjs-portal{display:none!important}")
    page.get_by_text("Мир вам").first.wait_for(timeout=90_000)
    time.sleep(1.0)
    nav = page.locator('[aria-label="Основная навигация"]')
    tabs = [
        ("Дом", "home"), ("Календарь", "calendar"), ("Молитва", "prayer"),
        ("Библиотека", "word"), ("Карта", "map"), ("Ещё", "more"),
    ]
    for label, key in tabs:
        try:
            nav.get_by_text(label, exact=True).first.click(timeout=15_000)
        except Exception:
            nav.get_by_role("tab", name=label).first.click(timeout=15_000)
        time.sleep(1.4 if key != "map" else 3.0)
        rep = page.evaluate(OVERFLOW_JS)
        if rep["sw"] > rep["cw"] or rep["offenders"]:
            report[f"{tag} {key}"] = rep
        if (w, h) == (320, 568) and key in ("home", "more") and theme == "light":
            page.screenshot(path=f"{OUT}/{tag}_{key}.png")
        if (w, h) == (320, 568) and key == "more" and theme == "dark":
            page.screenshot(path=f"{OUT}/{tag}_{key}.png")
    page.close()


def main():
    only = sys.argv[1] if len(sys.argv) > 1 else None
    report = {}
    with sync_playwright() as p:
        browser = p.chromium.launch()

        for w, h, name in VIEWPORTS:
            if only and only not in name:
                continue
            tag = name
            # онбординг (свежий профиль)
            ctx = browser.new_context(
                viewport={"width": w, "height": h}, device_scale_factor=2,
                locale="ru-RU", timezone_id="Europe/Moscow",
            )
            ctx.add_init_script("try{localStorage.clear()}catch(e){}")
            page = ctx.new_page()
            flow_onboarding(page, w, h, tag, SHOT_PLAN, report)
            ctx.close()

            # основное приложение: светлая и тёмная темы
            for theme in ("light", "dark"):
                ctx2 = browser.new_context(
                    viewport={"width": w, "height": h}, device_scale_factor=2,
                    locale="ru-RU", timezone_id="Europe/Moscow",
                )
                theme_js = (
                    'localStorage.setItem("pr.onboarded","true");'
                    + ('localStorage.setItem("pr.theme", JSON.stringify("dark"));' if theme == "dark" else "")
                )
                ctx2.add_init_script(theme_js)
                page2 = ctx2.new_page()
                flow_app(page2, w, h, f"{tag}-{theme}", report, theme)
                ctx2.close()

        browser.close()

    bad = 0
    print("=" * 72)
    for key in sorted(report):
        v = report[key]
        if key.endswith(("step0", "step3")) or " overflow" in key or " " in key and key.split()[-1] in ("home", "calendar", "prayer", "word", "map", "more"):
            flag = "OK " if (v["sw"] <= v["cw"] and not v["offenders"]) else "!!!"
            if flag == "!!!":
                bad += 1
            print(f"[{flag}] {key}: sw={v['sw']} cw={v['cw']}"
                  + (f" offenders={v['offenders']}" if v["offenders"] else ""))
        elif "datefield" in key:
            ok = v and v["inside"] is True and "none" in str(v["appearance"]) and v["minWidth"] == "0px"
            if not ok:
                bad += 1
            print(f"[{'OK ' if ok else '!!!'}] {key}: {json.dumps(v, ensure_ascii=False)}")
        elif "kbd420" in key and "overflow" not in key:
            ok = v and v["visible"]
            if not ok:
                bad += 1
            print(f"[{'OK ' if ok else '!!!'}] {key}: {json.dumps(v)}")
    print("=" * 72)
    print("screenshots:", sorted(os.listdir(OUT)))
    print("PROBLEMS:", bad)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
