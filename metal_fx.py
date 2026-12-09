import math
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

def _make_metal_sheet(w, h, rng, user_col):
    style = rng.randint(0, 4)
    np_rng = np.random.default_rng(rng.randint(1, 999999))
    tin = (np.array(user_col, dtype=np.float32) * 0.35 + np.array([135, 142, 148], dtype=np.float32) * 0.65)
    sheet = Image.new("RGBA", (w, h), (*tin.astype(np.uint8), 255))
    sd = ImageDraw.Draw(sheet, "RGBA")

    if style == 0:
        # 1. Мятый оцинкованный профнастил с рёбрами и вмятинами
        rib = max(36, w // 14)
        for x in range(0, w, rib):
            sd.rectangle([x, 0, x + rib // 3, h], fill=(215, 222, 228, 255))
            sd.rectangle([x + rib // 3, 0, x + rib * 2 // 3, h], fill=(92, 98, 105, 255))
        for _ in range(rng.randint(6, 15)):
            dx, dy = rng.randint(0, w), rng.randint(0, h)
            dw, dh = rng.randint(25, 85), rng.randint(14, 45)
            sd.ellipse([dx - dw, dy - dh, dx + dw, dy + dh], fill=(68, 72, 78, 175))
            sd.arc([dx - dw, dy - dh, dx + dw, dy + dh], start=190, end=350, fill=(235, 240, 245, 210), width=3)
    elif style == 1:
        # 2. Облупившаяся старая краска поверх глубокой рыже-бурой ржавчины
        paint = rng.choice([(68, 172, 162), (72, 138, 198), (188, 76, 68), (218, 216, 204)])
        sheet = Image.new("RGBA", (w, h), (*paint, 255))
        sd = ImageDraw.Draw(sheet, "RGBA")
        for _ in range(rng.randint(8, 18)):
            cx, cy = rng.randint(0, w), rng.randint(0, h)
            rad = rng.randint(max(45, min(w, h) // 10), max(110, min(w, h) // 4))
            pts = [(int(cx + math.cos(math.radians(a)) * rad * rng.uniform(0.5, 1.35)),
                    int(cy + math.sin(math.radians(a)) * rad * rng.uniform(0.5, 1.35))) for a in range(0, 360, 20)]
            sd.polygon(pts, fill=(134, 62, 28, 245), outline=(48, 24, 14, 255))
            inner = [(int(cx + (px - cx) * 0.65), int(cy + (py - cy) * 0.65)) for px, py in pts]
            sd.polygon(inner, fill=(84, 38, 18, 245))
    elif style == 2:
        # 3. Сварные швы, стальные пластины и заклёпки
        gx, gy = rng.randint(int(w * 0.25), int(w * 0.75)), rng.randint(int(h * 0.25), int(h * 0.75))
        sd.line([(gx, 0), (gx, h)], fill=(42, 44, 48, 255), width=8)
        sd.line([(0, gy), (w, gy)], fill=(42, 44, 48, 255), width=8)
        for y in range(12, h, 14):
            sd.ellipse([gx - 7, y, gx + 7, y + 10], fill=(95, 98, 104, 255), outline=(30, 32, 35, 255))
        for rx in range(28, w, 68):
            sd.ellipse([rx - 6, gy - 22, rx + 6, gy - 10], fill=(175, 180, 186, 255), outline=(40, 42, 45, 255))
    elif style == 3:
        # 4. Царапанная сталь с предупреждающими диагональными полосами
        for k in range(-h, w + h, 110):
            sd.polygon([(k, 0), (k + 48, 0), (k - h + 48, h), (k - h, h)], fill=(28, 30, 34, 235))
        for _ in range(rng.randint(45, 95)):
            x0, y0 = rng.randint(0, w), rng.randint(0, h)
            sd.line([(x0, y0), (x0 + rng.randint(-120, 120), y0 + rng.randint(-120, 120))], fill=(235, 240, 245, 190), width=rng.randint(1, 3))
    else:
        # 5. Окисленная патина с кракелюром и точечной коррозией
        sheet = Image.new("RGBA", (w, h), (78, 164, 152, 255))
        sd = ImageDraw.Draw(sheet, "RGBA")
        for _ in range(rng.randint(120, 260)):
            rx, ry, rr = rng.randint(0, w), rng.randint(0, h), rng.randint(3, 18)
            sd.ellipse([rx - rr, ry - rr, rx + rr, ry + rr], fill=rng.choice([(148, 72, 32, 210), (186, 102, 42, 195), (62, 32, 18, 220)]))

    arr = np.array(sheet, dtype=np.float32)
    arr[:, :, :3] = np.clip(arr[:, :, :3] + np_rng.normal(0.0, 16.0, (h, w, 1)), 0, 255)
    return Image.fromarray(arr.astype(np.uint8), "RGBA")

def draw_metal_overlay(w, h, rng, colors):
    sheet = _make_metal_sheet(w, h, rng, rng.choice(colors))
    mask = Image.new("L", (w, h), 0)
    md = ImageDraw.Draw(mask)
    st = rng.randint(0, 4)

    if st == 0:
        c, cw, ch = rng.randint(0, 3), int(w * 0.68), int(h * 0.44)
        polys = [[(0, 0), (cw, 0), (int(cw * 0.58), int(ch * 0.62)), (0, ch)], [(w, 0), (w - cw, 0), (w - int(cw * 0.58), int(ch * 0.62)), (w, ch)],
                 [(0, h), (cw, h), (int(cw * 0.58), h - int(ch * 0.62)), (0, h - ch)], [(w, h), (w - cw, h), (w - int(cw * 0.58), h - int(ch * 0.62)), (w, h - ch)]]
        md.polygon(polys[c], fill=255)
    elif st == 1:
        y1, y2, th = rng.randint(int(h * 0.1), int(h * 0.65)), rng.randint(int(h * 0.1), int(h * 0.65)), rng.randint(max(110, h // 6), max(190, h // 3))
        md.polygon([(-20, y1), (w + 20, y2), (w + 20, y2 + th), (-20, y1 + th)], fill=255)
    elif st == 2:
        bw, bh = int(w * 0.13), int(h * 0.10)
        md.rectangle([0, 0, w, h], fill=255); md.rectangle([bw, bh, w - bw, h - bh], fill=0)
    elif st == 3:
        x0, vw = rng.choice([0, w - int(w * 0.34)]), int(w * 0.34)
        md.polygon([(x0 + rng.randint(-8, 8), y) for y in range(0, h + 20, 24)] + list(reversed([(x0 + vw + rng.randint(-8, 8), y) for y in range(0, h + 20, 24)])), fill=255)
    else:
        for _ in range(rng.randint(2, 4)):
            cx, cy, rw, rh = rng.randint(int(w * 0.18), int(w * 0.82)), rng.randint(int(h * 0.18), int(h * 0.82)), rng.randint(w // 5, w // 2), rng.randint(h // 9, h // 4)
            md.polygon([(cx - rw, cy - rh), (cx + rw, cy - rh + 12), (cx + rw - 10, cy + rh), (cx - rw, cy + rh)], fill=255)

    sheet.putalpha(mask)
    return sheet
