import math
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

def _make_bark_sheet(w, h, rng):
    species = rng.randint(0, 5)
    np_rng = np.random.default_rng(rng.randint(1, 999999))
    vert = rng.random() > 0.45

    if species == 1:
        # Берёзовая береста (светлая кора + чёрные горизонтальные чечевички и трещины)
        base = np.array([224, 220, 212], dtype=np.float32)
    elif species == 0:
        # Сосновая чешуйчатая кора (красновато-коричневые пластины)
        base = np.array([138, 92, 74], dtype=np.float32)
    elif species == 5:
        # Оголённая волокнистая древесина с тёплым янтарным оттенком
        base = np.array([178, 144, 108], dtype=np.float32)
    else:
        # Старый лесной ствол (дуб/ель/липа)
        base = np.array([112, 106, 98], dtype=np.float32)

    gw, gh = (max(64, w // 4), max(24, h // 16)) if vert else (max(24, w // 16), max(64, h // 4))
    ridge = np_rng.normal(0.5, 0.22, (gh, gw)).astype(np.float32)
    r_im = Image.fromarray(np.clip(ridge * 255, 0, 255).astype(np.uint8), "L").resize((w, h), Image.Resampling.BILINEAR)
    rd = ImageDraw.Draw(r_im)

    # Глубокие продольные и поперечные трещины коры
    for _ in range(rng.randint(35, 85)):
        if vert:
            x = rng.randint(0, w)
            pts = [(x + rng.randint(-8, 8), y) for y in range(0, h + 20, max(16, h // 14))]
        else:
            y = rng.randint(0, h)
            pts = [(x, y + rng.randint(-8, 8)) for x in range(0, w + 20, max(16, w // 14))]
        rd.line(pts, fill=rng.randint(10, 55), width=rng.randint(2, max(4, min(w, h) // 140)))
        rd.line([(px + 2, py + 2) for px, py in pts], fill=rng.randint(195, 245), width=rng.randint(1, 3))

    h_arr = np.array(r_im.filter(ImageFilter.GaussianBlur(1.1)), dtype=np.float32) / 255.0
    gy, gx = np.gradient(h_arr)
    shade = np.clip(0.75 + gx * 3.8 + gy * 2.6 + (h_arr - 0.5) * 0.65 + np_rng.normal(0.0, 0.04, (h, w)), 0.18, 1.32)
    rgb = np.clip(base[None, None, :] * shade[:, :, None], 0, 255).astype(np.uint8)
    sheet = Image.fromarray(np.concatenate([rgb, np.full((h, w, 1), 255, dtype=np.uint8)], axis=2), "RGBA")
    sd = ImageDraw.Draw(sheet, "RGBA")

    if species == 1:
        # Чёрные горизонтальные штрихи бересты
        for _ in range(rng.randint(45, 95)):
            bx, by = rng.randint(0, w), rng.randint(0, h)
            bw, bh = rng.randint(18, max(35, w // 8)), rng.randint(2, 7)
            sd.ellipse([bx, by, bx + bw, by + bh], fill=(24, 22, 20, rng.randint(170, 245)))
    elif species == 2:
        # Яркий горчично-жёлтый и оранжевый лишайник (Xanthoria)
        for _ in range(rng.randint(18, 45)):
            lx, ly = rng.randint(0, w), rng.randint(0, h)
            for _ in range(rng.randint(6, 16)):
                ox, oy = rng.gauss(0, 18), rng.gauss(0, 18)
                r = rng.randint(3, 11)
                c = rng.choice([(224, 172, 28, 230), (235, 138, 22, 225), (198, 184, 52, 215)])
                sd.ellipse([lx + ox - r, ly + oy - r, lx + ox + r, ly + oy + r], fill=c)
    elif species == 3:
        # Насыщенный зелёный бархатный мох и светло-бирюзовый лишайник
        for _ in range(rng.randint(12, 30)):
            mx, my = rng.randint(0, w), rng.randint(0, h)
            for _ in range(rng.randint(10, 25)):
                ox, oy = rng.gauss(0, 26), rng.gauss(0, 26)
                r = rng.randint(4, 15)
                c = rng.choice([(54, 118, 36, 225), (78, 146, 44, 220), (146, 188, 164, 210)])
                sd.ellipse([mx + ox - r, my + oy - r, mx + ox + r, my + oy + r], fill=c)
    elif species == 5:
        # Тёмный сучок дерева с годовыми кольцами
        kx, ky = rng.randint(int(w * 0.25), int(w * 0.75)), rng.randint(int(h * 0.25), int(h * 0.75))
        for kr in range(max(45, min(w, h) // 7), 8, -7):
            sd.ellipse([kx - kr, ky - int(kr * 1.4), kx + kr, ky + int(kr * 1.4)], outline=(82, 56, 36, 200), width=3)
        sd.ellipse([kx - 14, ky - 22, kx + 14, ky + 22], fill=(42, 28, 18, 245))
    return sheet

def draw_wood_overlay(w, h, rng):
    sheet = _make_bark_sheet(w, h, rng)
    mask = Image.new("L", (w, h), 0)
    md = ImageDraw.Draw(mask)
    st = rng.randint(0, 4)

    if st == 0:
        # Угловой отрыв коры
        c, cw, ch = rng.randint(0, 3), int(w * 0.68), int(h * 0.44)
        polys = [[(0, 0), (cw, 0), (int(cw * 0.55), int(ch * 0.65)), (0, ch)], [(w, 0), (w - cw, 0), (w - int(cw * 0.55), int(ch * 0.65)), (w, ch)],
                 [(0, h), (cw, h), (int(cw * 0.55), h - int(ch * 0.65)), (0, h - ch)], [(w, h), (w - cw, h), (w - int(cw * 0.55), h - int(ch * 0.65)), (w, h - ch)]]
        md.polygon(polys[c], fill=255)
    elif st == 1:
        # Диагональный кусок ствола / щепка
        y1, y2, th = rng.randint(int(h * 0.1), int(h * 0.65)), rng.randint(int(h * 0.1), int(h * 0.65)), rng.randint(max(110, h // 6), max(190, h // 3))
        md.polygon([(-20, y1), (w + 20, y2), (w + 20, y2 + th), (-20, y1 + th)], fill=255)
    elif st == 2:
        # Вертикальный ствол сбоку
        x0, vw = rng.choice([0, w - int(w * 0.34)]), int(w * 0.34)
        md.polygon([(x0 + rng.randint(-10, 10), y) for y in range(0, h + 20, 22)] + list(reversed([(x0 + vw + rng.randint(-10, 10), y) for y in range(0, h + 20, 22)])), fill=255)
    elif st == 3:
        # Рамка из коры по периметру (центр прозрачный под видео)
        bw, bh = int(w * 0.13), int(h * 0.10)
        md.rectangle([0, 0, w, h], fill=255); md.rectangle([bw, bh, w - bw, h - bh], fill=0)
    else:
        # Несколько рваных кусков коры вразброс
        for _ in range(rng.randint(2, 3)):
            cx, cy, rw, rh = rng.randint(int(w * 0.2), int(w * 0.8)), rng.randint(int(h * 0.2), int(h * 0.8)), rng.randint(w // 4, w // 2), rng.randint(h // 8, h // 4)
            md.polygon([(cx - rw, cy - rh), (cx + rw, cy - rh + 14), (cx + rw - 12, cy + rh), (cx - rw, cy + rh)], fill=255)

    sheet.putalpha(mask)
    return sheet
