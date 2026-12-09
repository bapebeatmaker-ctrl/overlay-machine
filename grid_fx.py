import math
import random
import numpy as np
from PIL import Image, ImageDraw

def _add_wear(img, rng):
    arr = np.array(img, dtype=np.float32)
    np_rng = np.random.default_rng(rng.randint(1, 999999))
    grain = np_rng.normal(0.0, 12.0, (img.height, img.width, 1))
    arr[:, :, :3] = np.clip(arr[:, :, :3] + grain, 0, 255)
    return Image.fromarray(arr.astype(np.uint8), "RGBA")

def draw_grid_overlay(w, h, rng, colors, progress=0.5, is_anim=False):
    col = rng.choice(colors)
    dark_col = tuple(max(0, int(c * 0.48)) for c in col)
    light_col = tuple(min(255, int(c * 1.25 + 22)) for c in col)
    mode = rng.randint(0, 7)

    # Небольшое живое смещение/параллакс при анимации
    ox = int(math.sin(progress * math.tau) * (w * 0.02)) if is_anim else 0
    oy = int(math.cos(progress * math.tau) * (h * 0.02)) if is_anim else 0

    if mode == 0:
        # 1. Проволочная сетка (крупная, средняя или мелкая) с объёмным бликом
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(img, "RGBA")
        step = rng.choice([max(28, min(w, h) // 22), max(54, min(w, h) // 11), max(95, min(w, h) // 6)])
        lw = max(2, step // 14)
        for x in range(-step + (ox % step), w + step, step):
            d.line([(x, 0), (x, h)], fill=(*col, 248), width=lw)
            d.line([(x + 1, 0), (x + 1, h)], fill=(*light_col, 160), width=1)
        for y in range(-step + (oy % step), h + step, step):
            d.line([(0, y), (w, y)], fill=(*col, 248), width=lw)
            d.line([(0, y + 1), (w, y + 1)], fill=(*light_col, 160), width=1)
        return _add_wear(img, rng)

    # Для остальных режимов — сплошной лист с вырезанными прозрачными окнами
    sheet = Image.new("RGBA", (w, h), (*col, 250))
    mask = Image.new("L", (w, h), 255)
    md = ImageDraw.Draw(mask)
    sd = ImageDraw.Draw(sheet, "RGBA")

    if mode == 1:
        # 2. Перфорированный металлический лист (мелкая, средняя или крупная круглая перфорация)
        step = rng.choice([max(20, min(w, h) // 32), max(34, min(w, h) // 18), max(54, min(w, h) // 11)])
        r = int(step * rng.uniform(0.30, 0.38))
        stagger = rng.random() > 0.45
        for row, y in enumerate(range(-step + (oy % step), h + step, step)):
            shift_x = (step // 2) if (stagger and row % 2 == 1) else 0
            for x in range(-step + (ox % step) + shift_x, w + step, step):
                md.ellipse([x - r, y - r, x + r, y + r], fill=0)
                sd.arc([x - r - 2, y - r - 2, x + r + 2, y + r + 2], start=35, end=215, fill=(*dark_col, 220), width=2)
    elif mode == 2:
        # 3. Сотовая кольцевая решётка (крупные кольца + мелкие кольца-перемычки)
        step = max(68, min(w, h) // 8)
        r_big, r_sm = int(step * 0.34), int(step * 0.14)
        for y in range(-step + (oy % step), h + step, step):
            for x in range(-step + (ox % step), w + step, step):
                md.ellipse([x - r_big, y - r_big, x + r_big, y + r_big], fill=0)
                sd.ellipse([x - r_big - 5, y - r_big - 5, x + r_big + 5, y + r_big + 5], outline=(*light_col, 210), width=4)
                mx, my = x + step // 2, y + step // 2
                md.ellipse([mx - r_sm, my - r_sm, mx + r_sm, my + r_sm], fill=0)
                sd.ellipse([mx - r_sm - 3, my - r_sm - 3, mx + r_sm + 3, my + r_sm + 3], outline=(*dark_col, 210), width=2)
    elif mode == 3:
        # 4. Крупные скруглённые квадратные окна с объёмной фаской и несущими рёбрами
        step = rng.choice([max(64, min(w, h) // 9), max(110, min(w, h) // 5)])
        pad = max(8, int(step * rng.uniform(0.14, 0.24)))
        for y in range(-step + (oy % step), h + step, step):
            for x in range(-step + (ox % step), w + step, step):
                md.rounded_rectangle([x + pad, y + pad, x + step - pad, y + step - pad], radius=max(6, step // 10), fill=0)
                sd.rounded_rectangle([x + pad - 3, y + pad - 3, x + step - pad + 3, y + step - pad + 3], radius=max(6, step // 10), outline=(*dark_col, 230), width=3)
    elif mode == 4:
        # 5. Вытянутые вентиляционные капсулы и парные щели «штрих-код»
        vert = rng.random() > 0.35
        cw, ch = (max(26, w // 22), max(85, h // 8)) if vert else (max(85, w // 8), max(26, h // 22))
        pw, ph = int(cw * 0.44), int(ch * 0.68)
        for y in range(-ch + (oy % ch), h + ch, ch):
            for x in range(-cw + (ox % cw), w + cw, cw):
                md.rounded_rectangle([x + (cw - pw) // 2, y + (ch - ph) // 2, x + (cw + pw) // 2, y + (ch + ph) // 2], radius=min(pw, ph) // 2, fill=0)
    elif mode == 5:
        # 6. Кассетные секции с горизонтальными рёбрами жёсткости и строчками квадратных окон
        row_h = max(72, h // 9)
        for idx, y in enumerate(range(-row_h + (oy % row_h), h + row_h, row_h)):
            if idx % 2 == 0:
                sq = max(16, row_h // 3)
                for x in range(12, w - 12, sq * 2):
                    md.rectangle([x, y + (row_h - sq) // 2, x + sq, y + (row_h + sq) // 2], fill=0)
            else:
                sd.rectangle([0, y + 6, w, y + row_h - 6], outline=(*dark_col, 235), width=4)
                sd.line([(0, y + row_h // 2), (w, y + row_h // 2)], fill=(*light_col, 200), width=3)
    elif mode == 6:
        # 7. Радиальная решётка-мишень с концентрическими кольцами и спицами
        cx, cy = w // 2 + ox * 2, h // 2 + oy * 2
        max_r = int(math.hypot(w, h) * 0.6)
        step_r = max(36, min(w, h) // 12)
        for r_cur in range(step_r, max_r, step_r):
            md.ellipse([cx - r_cur, cy - r_cur, cx + r_cur, cy + r_cur], outline=0, width=int(step_r * 0.58))
        for a_deg in range(0, 360, 20):
            rad = math.radians(a_deg)
            sd.line([(cx, cy), (int(cx + math.cos(rad) * max_r), int(cy + math.sin(rad) * max_r))], fill=(*col, 255), width=max(8, step_r // 3))
    else:
        # 8. Двойная 3D-решётка с параллаксом (передний + смещённый задний слой ячеек)
        step = max(76, min(w, h) // 7)
        pad = int(step * 0.18)
        for y in range(-step + (oy % step), h + step, step):
            for x in range(-step + (ox % step), w + step, step):
                md.rectangle([x + pad, y + pad, x + step - pad, y + step - pad], fill=0)
        # Второй слой решётки со смещением внутри прозрачных окон
        off_x, off_y = step // 3 + ox, step // 3 + oy
        lw2 = max(4, step // 10)
        for x in range(-step + off_x, w + step, step):
            sd.line([(x, 0), (x, h)], fill=(*dark_col, 225), width=lw2)
        for y in range(-step + off_y, h + step, step):
            sd.line([(0, y), (w, y)], fill=(*dark_col, 225), width=lw2)

    sheet.putalpha(mask)
    return _add_wear(sheet, rng)
