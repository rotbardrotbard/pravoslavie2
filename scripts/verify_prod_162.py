"""Проверка прода pravoslavie.vercel.app: маркеры версии в JS-чанках и в HTML."""
import re
import sys
import time
import urllib.request

BASE = "https://pravoslavie.vercel.app"
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"}


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def chunk_urls() -> list[str]:
    html = fetch(BASE + "/").decode("utf-8", "ignore")
    urls = set(re.findall(r'src="(/_next/static/[^"]+\.js)"', html))
    urls |= set(re.findall(r'href="(/_next/static/[^"]+\.js)"', html))
    urls |= set(re.findall(r'"(/_next/static/chunks/[^"]+\.js)"', html))
    return sorted(f"{BASE}{u}" if u.startswith("/") else u for u in urls)


def all_text() -> str:
    html = fetch(BASE + "/").decode("utf-8", "ignore")
    parts = [html]  # HTML: мета viewport
    css_urls = set(re.findall(r'href="(/_next/static/[^"]+\.css)"', html))
    for u in sorted(css_urls):
        try:
            parts.append(fetch(f"{BASE}{u}").decode("utf-8", "ignore"))  # CSS: фикс поля даты
        except Exception as e:  # noqa: BLE001
            print("  css fail:", u.rsplit("/", 1)[-1], e)
    for u in chunk_urls():
        try:
            parts.append(fetch(u).decode("utf-8", "ignore"))
        except Exception as e:  # noqa: BLE001
            print("  chunk fail:", u.rsplit("/", 1)[-1], e)
    return "\n".join(parts)


POSITIVE = [
    ("версия 1.6.8", '1.6.8'),
    ("иконка-серафим в шапке", 'seraph-192.png'),
    ("manifest «На экран домой»", 'manifest.webmanifest'),
    ("избранное: молитвы (тост)", 'Молитва сохранена'),
    ("онбординг: «Пропустить знакомство»", 'Пропустить знакомство'),
    ("аналитика: insights-скрипт", '_vercel/insights/script.js'),
    ("аналитика: события (tab_open и др.)", 'prayer_reader_open'),
    ("мета: viewport-fit=cover", 'viewport-fit=cover'),
    ("мета: interactive-widget=resizes-content", 'interactive-widget=resizes-content'),
    ("safe-area в шапке", 'safe-area-inset-top'),
    ("фикс поля даты (appearance)", 'min-width:0'),
    ("Пс 50: Наипаче омый", 'Наипаче омый'),
    ("Пс 50: безвестная и тайная премудрости", 'безвестная и тайная премудрости Твоея'),
    ("Пс 50: на олтарь", 'на олтарь'),
    ("Оптинская: наставь", 'наставь и поддержи'),
    ("славословие в тексте молитвы", 'Яко Твое есть Царство и сила, и слава Отца и Сына и Святаго Духа, ныне и присно и во веки веков. Аминь.'),
    ("имя без аватара (fields=first_name)", 'first_name'),
    ("обтекание читалки float-left", 'float-left mr-4 mb-2'),
]
NEGATIVE = [
    ("нет версии 1.6.7", '1.6.7'),
    ("нет версии 1.6.6", '1.6.6'),
    ("нет версии 1.6.5", '1.6.5'),
    ("нет версии 1.6.4", '1.6.4'),
    ("нет ошибочного «тайну мудрости»", 'тайну мудрости'),
    ("нет «Мя омыйши»", 'Мя омыйши'),
    ("нет «на алтарь»", 'на алтарь'),
    ("нет «всесожегаемую»", 'всесожегаемую'),
    ("нет констант каталога подарков", "OK_GIFTS"),
    ("нет кнопки «Отправить подарок»", "Отправить подарок"),
    ("нет модалки GiftModal", "GiftModal"),
    ("нет запроса pic_4 (аватар ОК)", "pic_4"),
    ("нет VK photo_200", "photo_200"),
]

deadline = time.time() + 600
while True:
    try:
        txt = all_text()
    except Exception as e:  # noqa: BLE001
        print("site error:", e)
        txt = ""
    ok_pos = [(name, m in txt) for name, m in POSITIVE]
    ok_neg = [(name, m not in txt) for name, m in NEGATIVE]
    status = "OK" if all(v for _, v in ok_pos + ok_neg) else "WAIT/FAIL"
    print(time.strftime("%H:%M:%S"), "chunks:", txt.count("webpack") or "?", "status:", status)
    if status == "OK" or time.time() > deadline:
        for n, v in ok_pos:
            print(("  [+] " if v else "  [-] ") + n)
        for n, v in ok_neg:
            print(("  [+] " if v else "  [FAIL] ") + n)
        sys.exit(0 if status == "OK" else 1)
    time.sleep(45)
