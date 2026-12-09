import math
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

def fast_erode(img, amount=0.15):
    arr = np.array(img, dtype=np.uint8)
    if arr.shape[2] < 4:
        return img
    rng = np.random.default_rng(42)
    noise = rng.random(arr.shape[:2])
    arr[:, :, 3] = np.where(noise < amount, (arr[:, :, 3] * 0.25).astype(np.uint8), arr[:, :, 3])
    return Image.fromarray(arr, "RGBA")

def draw_crumpled_paper(w, h, rng, color_rgb=(242, 242, 240), progress=0.0):
    # Настоящий стоп-моушен (смена рельефа складок каждые ~0.12 сек)
    step_seed = int(rng.randint(1, 99999) + int(progress * 8.5) * 7919)
    r = random.Random(step_seed)
    np_rng = np.random.default_rng(step_seed)

    gw, gh = max(48, w // 12), max(48, h // 12)
    grid = np_rng.uniform(0.25, 0.85, (gh, gw)).astype(np.float32)

    # Добавляем резкие заломы и складки бумаги
    ridge_img = Image.fromarray((grid * 255).astype(np.uint8), "L")
    rd = ImageDraw.Draw(ridge_img)
    for _ in range(r.randint(28, 52)):
        pts = [(r.randint(-10, gw + 10), r.randint(-10, gh + 10)) for _ in range(r.randint(3, 5))]
        rd.line(pts, fill=r.randint(215, 255), width=1)
        pts_sh = [(x + 1, y + 1) for x, y in pts]
        rd.line(pts_sh, fill=r.randint(45, 115), width=1)

    height_map = ridge_img.resize((w, h), Image.Resampling.BILINEAR).filter(ImageFilter.GaussianBlur(1.4))
    h_arr = np.array(height_map, dtype=np.float32) / 255.0

    # Освещение рельефа (светотень складок как при студийном свете)
    gy, gx = np.gradient(h_arr)
    shade = np.clip(0.86 + gx * 4.8 + gy * 3.6 + (h_arr - 0.5) * 0.38, 0.42, 1.15)
    grain = np_rng.normal(0.0, 0.025, (h, w)).astype(np.float32)
    shade = np.clip(shade + grain, 0.35, 1.18)

    base = np.array(color_rgb, dtype=np.float32)
    rgb = np.clip(base[None, None, :] * shade[:, :, None], 0, 255).astype(np.uint8)
    alpha = np.full((h, w, 1), 255, dtype=np.uint8)
    return Image.fromarray(np.concatenate([rgb, alpha], axis=2), "RGBA")

def _make_cardboard_sheet(w, h, rng, base_rgb):
    variant = rng.randint(0, 11)
    np_rng = np.random.default_rng(rng.randint(1, 999999))
    c_main = np.array(base_rgb if sum(base_rgb) < 680 else (182, 138, 92), dtype=np.float32)
    c_dark = c_main * 0.22
    c_light = np.clip(c_main * 1.24 + 18, 0, 255)

    sheet = Image.new("RGBA", (w, h), (*c_main.astype(np.uint8), 255))
    draw = ImageDraw.Draw(sheet, "RGBA")

    if variant in (0, 1, 2, 3, 4):
        # Срезы гофрокартона с волнами и чёрными полостями (горизонтальные и вертикальные)
        vert = variant in (1, 3)
        span = w if vert else h
        length = h if vert else w
        step = rng.randint(16, 38)
        amp = step * rng.uniform(0.32, 0.44)
        freq = rng.uniform(0.04, 0.11)
        for pos in range(0, span, step):
            pts = []
            for t in range(0, length + 8, 6):
                off = math.sin(t * freq + pos * 0.3) * amp
                pts.append((int(pos + step * 0.5 + off), t) if vert else (t, int(pos + step * 0.5 + off)))
            if vert:
                draw.rectangle([pos, 0, pos + step - 2, length], fill=(*c_dark.astype(np.uint8), 255))
                draw.line([(pos, 0), (pos, length)], fill=(*c_light.astype(np.uint8), 255), width=max(2, step // 8))
            else:
                draw.rectangle([0, pos, length, pos + step - 2], fill=(*c_dark.astype(np.uint8), 255))
                draw.line([(0, pos), (length, pos)], fill=(*c_light.astype(np.uint8), 255), width=max(2, step // 8))
            draw.line(pts, fill=(*c_light.astype(np.uint8), 255), width=max(2, step // 6))
    elif variant in (5, 6, 7):
        # Плотный мелкий рубчик и ребристая гофра
        vert = (variant == 6)
        span = w if vert else h
        rib = rng.randint(8, 18)
        for p in range(0, span, rib):
            if vert:
                draw.rectangle([p, 0, p + rib // 2, h], fill=(*c_light.astype(np.uint8), 255))
                draw.rectangle([p + rib // 2, 0, p + rib, h], fill=(*(c_main * 0.62).astype(np.uint8), 255))
            else:
                draw.rectangle([0, p, w, p + rib // 2], fill=(*c_light.astype(np.uint8), 255))
                draw.rectangle([0, p + rib // 2, w, p + rib], fill=(*(c_main * 0.62).astype(np.uint8), 255))
    else:
        # Мятый крафт с заломами и сорванными лохмотьями верхнего слоя
        for p in range(0, h, 14):
            draw.line([(0, p), (w, p)], fill=(*(c_main * 0.78).astype(np.uint8), 255), width=3)
        for _ in range(rng.randint(6, 14)):
            pts = [(rng.randint(0, w), rng.randint(0, h)) for _ in range(4)]
            draw.line(pts, fill=(*(c_main * 0.45).astype(np.uint8), 255), width=4)
            draw.line([(x + 2, y + 2) for x, y in pts], fill=(*c_light.astype(np.uint8), 255), width=2)
        for _ in range(rng.randint(4, 9)):
            rx, ry = rng.randint(0, w - 80), rng.randint(0, h - 80)
            rw, rh = rng.randint(60, max(90, w // 3)), rng.randint(40, max(70, h // 4))
            tear = [(rx + rng.randint(-12, 12), ry), (rx + rw, ry + rng.randint(-12, 12)),
                    (rx + rw + rng.randint(-12, 12), ry + rh), (rx, ry + rh + rng.randint(-12, 12))]
            draw.polygon(tear, fill=(*(c_main * 0.48).astype(np.uint8), 255), outline=(*c_light.astype(np.uint8), 255))

    # Бумажные волокна и ворсинки
    arr = np.array(sheet, dtype=np.float32)
    fibers = np_rng.normal(0.0, 14.0, (h, w, 1))
    arr[:, :, :3] = np.clip(arr[:, :, :3] + fibers, 0, 255)
    return Image.fromarray(arr.astype(np.uint8), "RGBA")

def draw_corrugated_cardboard(w, h, rng, base_rgb):
    sheet = _make_cardboard_sheet(w, h, rng, base_rgb)
    mask = Image.new("L", (w, h), 0)
    md = ImageDraw.Draw(mask)
    shape_type = rng.randint(0, 5)

    if shape_type == 0:
        # Диагональная лента под углом
        y1, y2 = rng.randint(int(h * 0.1), int(h * 0.65)), rng.randint(int(h * 0.1), int(h * 0.65))
        th = rng.randint(max(90, h // 7), max(160, h // 4))
        poly = [(-20, y1), (w + 20, y2), (w + 20, y2 + th), (-20, y1 + th)]
        md.polygon(poly, fill=255)
    elif shape_type == 1:
        # Угловой оторванный кусок (верхний или нижний угол)
        corner = rng.randint(0, 3)
        cw, ch = int(w * rng.uniform(0.45, 0.85)), int(h * rng.uniform(0.3, 0.55))
        if corner == 0: poly = [(0, 0), (cw, 0), (int(cw * 0.6), int(ch * 0.6)), (0, ch)]
        elif corner == 1: poly = [(w, 0), (w - cw, 0), (w - int(cw * 0.6), int(ch * 0.6)), (w, ch)]
        elif corner == 2: poly = [(0, h), (cw, h), (int(cw * 0.6), h - int(ch * 0.6)), (0, h - ch)]
        else: poly = [(w, h), (w - cw, h), (w - int(cw * 0.6), h - int(ch * 0.6)), (w, h - ch)]
        md.polygon(poly, fill=255)
    elif shape_type == 2:
        # Вертикальная рваная полоса слева или справа
        x0 = rng.choice([0, w - int(w * rng.uniform(0.22, 0.42))])
        vw = int(w * rng.uniform(0.22, 0.42))
        pts_l = [(x0 + rng.randint(-8, 8), y) for y in range(0, h + 20, 24)]
        pts_r = [(x0 + vw + rng.randint(-8, 8), y) for y in range(0, h + 20, 24)]
        md.polygon(pts_l + list(reversed(pts_r)), fill=255)
    elif shape_type == 3:
        # 2–3 оторванных многоугольных куска картона в разных частях экрана
        for _ in range(rng.randint(2, 3)):
            cx, cy = rng.randint(int(w * 0.15), int(w * 0.85)), rng.randint(int(h * 0.15), int(h * 0.85))
            rw, rh = rng.randint(w // 4, w // 2), rng.randint(h // 8, h // 4)
            poly = [(cx - rw + rng.randint(-15, 15), cy - rh), (cx + rw, cy - rh + rng.randint(-15, 15)),
                    (cx + rw + rng.randint(-15, 15), cy + rh), (cx - rw, cy + rh + rng.randint(-15, 15))]
            md.polygon(poly, fill=255)
    elif shape_type == 4:
        # Картонная рамка по краям (центр прозрачный под видео)
        bw, bh = int(w * 0.12), int(h * 0.09)
        md.rectangle([0, 0, w, h], fill=255)
        md.rectangle([bw, bh, w - bw, h - bh], fill=0)
    else:
        # Классическая рваная полоса с неровным краем
        y = rng.randint(int(h * 0.15), int(h * 0.72))
        th = rng.randint(max(80, h // 8), max(150, h // 4))
        top = [(x, y + rng.randint(-10, 10)) for x in range(0, w + 20, 20)]
        bot = [(x, y + th + rng.randint(-10, 10)) for x in range(0, w + 20, 20)]
        md.polygon(top + list(reversed(bot)), fill=255)

    sheet.putalpha(mask)
    return fast_erode(sheet, 0.08)

def draw_film_frames(w, h, rng, base_rgb, progress=0.0):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")
    col = (*base_rgb, 235)
    bar_w = max(24, w // 14)
    draw.rectangle([0, 0, bar_w, h], fill=col)
    draw.rectangle([w - bar_w, 0, w, h], fill=col)
    shift = int((progress * h) % 60)
    for y in range(-60 + shift, h + 60, 60):
        draw.rounded_rectangle([bar_w // 4, y, bar_w * 3 // 4, y + 26], radius=4, fill=(0, 0, 0, 0))
        draw.rounded_rectangle([w - bar_w * 3 // 4, y, w - bar_w // 4, y + 26], radius=4, fill=(0, 0, 0, 0))
    return img
