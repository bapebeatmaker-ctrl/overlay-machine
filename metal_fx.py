import math, random
from PIL import Image, ImageDraw

def draw_metal_overlay(w, h, rng, colors, progress=0.5, is_anim=False):
    step_seed = int(rng.randint(1, 99999) + (int(progress * 8.0) * 4729 if is_anim else 0))
    r = random.Random(step_seed)
    style = r.randint(0, 3)
    user_col = r.choice(colors)

    if style == 0:
        # 1. Крупный гофрированный профнастил с объёмными гранями и вмятинами
        sheet = Image.new("RGBA", (w, h), (132, 138, 146, 255))
        sd = ImageDraw.Draw(sheet, "RGBA")
        rib = max(48, w // 11)
        for x in range(0, w, rib):
            sd.rectangle([x, 0, x + rib // 3, h], fill=(214, 222, 230, 255))
            sd.rectangle([x + rib // 3, 0, x + rib * 2 // 3, h], fill=(78, 84, 92, 255))
        for _ in range(r.randint(5, 11)):
            dx, dy, dw, dh = r.randint(0, w), r.randint(0, h), r.randint(35, 95), r.randint(20, 55)
            sd.ellipse([dx - dw, dy - dh, dx + dw, dy + dh], fill=(56, 60, 66, 200))
            sd.arc([dx - dw, dy - dh, dx + dw, dy + dh], start=195, end=345, fill=(242, 246, 250, 235), width=4)
    elif style == 1:
        # 2. Облупившаяся старая краска поверх глубокой рыжей ржавчины
        paint = r.choice([(58, 168, 158), (64, 132, 196), (188, 68, 60), user_col])
        sheet = Image.new("RGBA", (w, h), (*paint, 255))
        sd = ImageDraw.Draw(sheet, "RGBA")
        for _ in range(r.randint(7, 15)):
            cx, cy = r.randint(0, w), r.randint(0, h)
            rad = r.randint(max(55, min(w, h) // 9), max(135, min(w, h) // 4))
            pts = [(int(cx + math.cos(math.radians(a)) * rad * r.uniform(0.55, 1.35)),
                    int(cy + math.sin(math.radians(a)) * rad * r.uniform(0.55, 1.35))) for a in range(0, 360, 24)]
            sd.polygon(pts, fill=(138, 62, 26, 255), outline=(42, 20, 12, 255))
            sd.polygon([(int(cx + (px - cx) * 0.62), int(cy + (py - cy) * 0.62)) for px, py in pts], fill=(78, 34, 16, 255))
    elif style == 2:
        # 3. Листовая сталь со сварными швами и заклёпками
        sheet = Image.new("RGBA", (w, h), (118, 124, 132, 255))
        sd = ImageDraw.Draw(sheet, "RGBA")
        gx, gy = r.randint(int(w * 0.25), int(w * 0.75)), r.randint(int(h * 0.25), int(h * 0.75))
        sd.line([(gx, 0), (gx, h)], fill=(36, 38, 42, 255), width=10)
        sd.line([(0, gy), (w, gy)], fill=(36, 38, 42, 255), width=10)
        for y in range(14, h, 18): sd.ellipse([gx - 9, y, gx + 9, y + 12], fill=(88, 92, 98, 255), outline=(24, 26, 30, 255))
        for rx in range(32, w, 74): sd.ellipse([rx - 8, gy - 26, rx + 8, gy - 10], fill=(192, 198, 204, 255), outline=(34, 36, 40, 255))
    else:
        # 4. Царапанная сталь с предупреждающими диагональными полосами
        sheet = Image.new("RGBA", (w, h), (146, 152, 158, 255))
        sd = ImageDraw.Draw(sheet, "RGBA")
        for k in range(-h, w + h, 120): sd.polygon([(k, 0), (k + 54, 0), (k - h + 54, h), (k - h, h)], fill=(26, 28, 32, 245))
        for _ in range(r.randint(35, 70)):
            x0, y0 = r.randint(0, w), r.randint(0, h)
            sd.line([(x0, y0), (x0 + r.randint(-140, 140), y0 + r.randint(-140, 140))], fill=(242, 246, 250, 215), width=r.randint(2, 4))

    mask, st = Image.new("L", (w, h), 0), r.randint(0, 3)
    md = ImageDraw.Draw(mask)
    if st == 0:
        c, cw, ch = r.randint(0, 3), int(w * 0.68), int(h * 0.45)
        polys = [[(0, 0), (cw, 0), (int(cw * 0.58), int(ch * 0.62)), (0, ch)], [(w, 0), (w - cw, 0), (w - int(cw * 0.58), int(ch * 0.62)), (w, ch)],
                 [(0, h), (cw, h), (int(cw * 0.58), h - int(ch * 0.62)), (0, h - ch)], [(w, h), (w - cw, h), (w - int(cw * 0.58), h - int(ch * 0.62)), (w, h - ch)]]
        md.polygon(polys[c], fill=255)
    elif st == 1:
        y1, y2, th = r.randint(int(h * 0.1), int(h * 0.65)), r.randint(int(h * 0.1), int(h * 0.65)), r.randint(max(115, h // 6), max(210, h // 3))
        md.polygon([(-20, y1), (w + 20, y2), (w + 20, y2 + th), (-20, y1 + th)], fill=255)
    elif st == 2:
        bw, bh = int(w * 0.13), int(h * 0.10); md.rectangle([0, 0, w, h], fill=255); md.rectangle([bw, bh, w - bw, h - bh], fill=0)
    else:
        x0, vw = r.choice([0, w - int(w * 0.35)]), int(w * 0.35)
        md.polygon([(x0 + r.randint(-10, 10), y) for y in range(0, h + 30, 35)] + list(reversed([(x0 + vw + r.randint(-10, 10), y) for y in range(0, h + 30, 35)])), fill=255)
    sheet.putalpha(mask)
    return sheet
