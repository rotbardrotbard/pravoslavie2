"""Генерация всех иконок приложения из «Симметричный серафим на тёмном фоне.png».

Кадрирует чёрный скруглённый квадрат с серафимом, измеряет радиус скругления
и собирает: favicon.ico (16/32/48), favicon-32.png, /icons/seraph-{32,180,192,512}.png
(скруглённые, прозрачные углы), apple-touch 180 (на сплошном чёрном),
полные квадраты для каталога ОК (1024/512) — в download/ok-catalog/.
"""
import glob
import os

import numpy as np
from PIL import Image

ROOT = "/home/z/my-project"
SRC = [x for x in glob.glob(os.path.join(ROOT, "upload", "*.png")) if "ерафим" in x][0]
OUT_ICONS = os.path.join(ROOT, "public", "icons")
OK_DIR = os.path.join(ROOT, "download", "ok-catalog")
os.makedirs(OUT_ICONS, exist_ok=True)
os.makedirs(OK_DIR, exist_ok=True)

im = Image.open(SRC).convert("RGB")
a = np.array(im)
gray = a.mean(axis=2)

# ── bbox чёрного квадрата ──
dark = gray < 100
ys, xs = np.where(dark)
l, t, r, b = xs.min(), ys.min(), xs.max(), ys.max()
print("dark bbox:", l, t, r, b, "size:", r - l + 1, b - t + 1)

# ── радиус скругления: спускаемся по левому краю до первой тёмной точки ──
col = dark[:, l + 1]
first_dark_y = int(np.argmax(col))
radius = first_dark_y - t
ratio = radius / (r - l + 1)
print("corner radius:", radius, f"ratio={ratio:.3f}")

# ── цвет квадрата (мода тёмных пикселей края) ──
edge = a[t : t + 5, l : r].reshape(-1, 3)
sq_color = tuple(int(v) for v in np.median(edge, axis=0))
print("square color:", sq_color)

# ── кадр с небольшим полем, доведённый до квадрата ──
M = 6
crop = im.crop((max(0, l - M), max(0, t - M), min(im.width, r + 1 + M), min(im.height, b + 1 + M)))
cw, ch = crop.size
S = max(cw, ch)
if cw != ch:
    sq = Image.new("RGB", (S, S), sq_color)
    sq.paste(crop, ((S - cw) // 2, (S - ch) // 2))
    crop = sq
W = crop.width
print("crop:", crop.size)

# маска скруглённого квадрата (в координатах кадра, радиус в долях стороны)
rr = int(round(ratio * W))

def rounded_mask(size: int, rad: int) -> Image.Image:
    m = Image.new("L", (size, size), 0)
    from PIL import ImageDraw

    d = ImageDraw.Draw(m)
    d.rounded_rectangle([0, 0, size - 1, size - 1], radius=rad, fill=255)
    return m

mask = rounded_mask(W, rr)

def make_rounded(size: int, path: str) -> None:
    """Скруглённая иконка с прозрачными углами (шапка, favicon, manifest)."""
    ic = crop.resize((size, size), Image.LANCZOS)
    m = rounded_mask(size, max(8, int(round(ratio * size))))
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(ic, (0, 0), m)
    out.save(path, optimize=True)
    print("rounded:", size, "->", path)

def make_apple(size: int, path: str) -> None:
    """apple-touch-icon: iOS не умеет прозрачность — заливаем углы чёрным."""
    ic = crop.resize((size, size), Image.LANCZOS)
    m = rounded_mask(size, max(4, int(round(ratio * size))))
    out = Image.new("RGB", (size, size), sq_color)
    out.paste(ic, (0, 0), m)
    out.save(path, optimize=True)
    print("apple:", size, "->", path)

def make_square(size: int, path: str) -> None:
    """Полный квадрат без скругления и прозрачности — каталог ОК."""
    full = Image.new("RGB", (W, W), sq_color)
    full.paste(crop, (0, 0), mask)  # углы за маской — цвет квадрата
    full = full.resize((size, size), Image.LANCZOS)
    full.save(path, optimize=True)
    print("square:", size, "->", path)

# PNG для шапки/manifest/favicon
make_rounded(512, os.path.join(OUT_ICONS, "seraph-512.png"))
make_rounded(192, os.path.join(OUT_ICONS, "seraph-192.png"))
make_rounded(64, os.path.join(OUT_ICONS, "seraph-64.png"))
make_rounded(32, os.path.join(OUT_ICONS, "seraph-32.png"))

# favicon
make_rounded(32, os.path.join(ROOT, "public", "favicon-32.png"))
base = crop.resize((64, 64), Image.LANCZOS)
bm = rounded_mask(64, max(6, int(round(ratio * 64))))
ico = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
ico.paste(base, (0, 0), bm)
ico.save(os.path.join(ROOT, "public", "favicon.ico"), sizes=[(16, 16), (32, 32), (48, 48)], optimize=True)
print("favicon.ico ok")

# apple-touch-icon 180 — сплошной фон
make_apple(180, os.path.join(OUT_ICONS, "seraph-180.png"))

# Каталог ОК: полный квадрат (ОК сам применяет маску при показе)
make_square(1024, os.path.join(OK_DIR, "seraph-ok-1024.png"))
make_square(512, os.path.join(OK_DIR, "seraph-ok-512.png"))

print("RATIO:", round(ratio, 4))
print("DONE")
