"""Разовая диагностика прода: какие маркеры 1.6.2 сходятся."""
import re
import urllib.request

BASE = "https://pravoslavie.vercel.app"
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"}


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


html = fetch(BASE + "/").decode("utf-8", "ignore")
urls = set(re.findall(r'src="(/_next/static/[^"]+\.js)"', html))
urls |= set(re.findall(r'href="(/_next/static/[^"]+\.js)"', html))
urls |= set(re.findall(r'"(/_next/static/[^"]+\.js)"', html))
urls = sorted(f"{BASE}{u}" if u.startswith("/") else u for u in urls)
print("chunks found:", len(urls))

parts = []
for u in urls:
    try:
        b = fetch(u)
        parts.append(b.decode("utf-8", "ignore"))
        print("  ok:", u.rsplit("/", 1)[-1], len(b))
    except Exception as e:  # noqa: BLE001
        print("  FAIL:", u.rsplit("/", 1)[-1], e)
txt = "\n".join(parts)
print("total bytes:", len(txt))

for name, m in [
    ("версия 1.6.2", "1.6.2"),
    ("fields=first_name", "first_name"),
    ("float-left читалка", "float-left mr-4 mb-2"),
]:
    print(("[+] " if m in txt else "[-] ") + name)
for name, m in [
    ("OK_GIFTS", "OK_GIFTS"),
    ("openOkGifts", "openOkGifts"),
    ("Отправить подарок", "Отправить подарок"),
    ("GiftModal", "GiftModal"),
    ("pic_4", "pic_4"),
    ("photo_200", "photo_200"),
]:
    print(("[+] нет " if m not in txt else "[FAIL] ЕСТЬ ") + name)

with open("/tmp/prod_chunks.txt", "w") as f:
    f.write(txt)
print("saved /tmp/prod_chunks.txt")
