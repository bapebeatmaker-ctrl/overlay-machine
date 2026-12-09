import math
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

RGB_PAL = [(255, 40, 70), (40, 255, 110), (45, 110, 255), (255, 235, 40), (0, 240, 255), (255, 50, 240), (255, 255, 255)]

def _pick_c(r, user_cols, mix_rgb, alpha=235):
    base = r.choice(RGB_PAL) if mix_rgb else r.choice(user_cols)
    return (*base, alpha)

def draw_glitch_overlay(w, h, rng, colors, progress=0.5, is_anim=False):
    step = int(rng.randint(1, 99999) + (int(progress * 16) * 733 if is_anim else 0))
    r = random.Random(step)
    np_rng = np.random.default_rng(step)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")

    # Авто-режим: если выбраны стандартные цвета или нажата анимация — чередуем цвета пользователя и RGB-пересветы
    mix_rgb = r.random() > 0.35
    mode = r.randint(0, 7)

    if is_anim and r.random() < 0.08:
        return img  # Короткая стробоскопическая вспышка/пауза

    if mode == 0:
        # 1. L-образный радужный RGB-столб сбоку + нижняя/верхняя лента трекинга (чистый центр!)
        bw, bh = max(45, int(w * r.uniform(0.11, 0.22))), max(40, int(h * r.uniform(0.08, 0.16)))
        sx = (w - bw) if r.random() > 0.5 else 0
        sy = (h - bh) if r.random() > 0.5 else 0
        for y in range(0, h, 8):
            draw.rectangle([sx, y, sx + bw, y + 6], fill=_pick_c(r, colors, mix_rgb, r.randint(140, 245)))
        for x in range(0, w, 14):
            draw.rectangle([x, sy, x + 11, sy + bh], fill=_pick_c(r, colors, mix_rgb, r.randint(150, 245)))
        draw.line([(0, sy), (w, sy)], fill=(255, 255, 255, 230), width=3)
    elif mode == 1:
        # 2. Сбой видеопамяти (VRAM Block & Teeth Glitch) с верхней/нижней гребёнкой зубцов
        th = max(36, int(h * 0.08))
        for x in range(0, w, 22):
            draw.rectangle([x, 0, x + 13, th], fill=_pick_c(r, colors, mix_rgb, 240))
            draw.rectangle([x + 6, h - th // 2, x + 18, h], fill=_pick_c(r, colors, mix_rgb, 230))
        for _ in range(r.randint(8, 22)):
            bw, bh = r.randint(24, w // 3), r.randint(8, h // 9)
            x, y = r.randint(0, max(1, w - bw)), r.randint(0, max(1, h - bh))
            draw.rectangle([x, y, x + bw, y + bh], fill=_pick_c(r, colors, mix_rgb, r.randint(130, 235)))
    elif mode == 2:
        # 3. Ослепительная горизонтальная CRT-вспышка / крестообразный пересвет
        cy = int(h * r.uniform(0.25, 0.75))
        glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow, "RGBA")
        c_main = _pick_c(r, colors, False, 245)
        gd.rectangle([0, cy - h // 14, w, cy + h // 14], fill=c_main)
        if r.random() > 0.45:
            cx = int(w * r.uniform(0.25, 0.85))
            gd.rectangle([cx - w // 12, 0, cx + w // 12, h], fill=(255, 255, 255, 230))
        img = glow.filter(ImageFilter.GaussianBlur(max(12, min(w, h) // 35)))
        draw = ImageDraw.Draw(img, "RGBA")
        for y in range(cy - h // 12, cy + h // 12, 6):
            draw.line([(0, y), (w, y)], fill=(255, 255, 255, 245), width=2)
    elif mode == 3:
        # 4. Вертикальные RGB-направляющие + волнистый джиттер по левому и правому краю
        for _ in range(r.randint(4, 9)):
            lx = r.choice([r.randint(int(w * 0.08), int(w * 0.28)), r.randint(int(w * 0.72), int(w * 0.92))])
            draw.line([(lx, 0), (lx, h)], fill=_pick_c(r, colors, mix_rgb, 225), width=r.randint(3, 8))
        for y in range(0, h, 6):
            jit = int(math.sin(y * 0.08 + progress * 20) * (w * 0.035) + r.randint(-8, 8))
            draw.line([(0, y), (max(6, int(w * 0.05) + jit), y)], fill=(255, 255, 255, 190), width=2)
            draw.line([(min(w - 6, int(w * 0.95) + jit), y), (w, y)], fill=(255, 255, 255, 190), width=2)
    elif mode == 4:
        # 5. Tartan / Cross-Hatch глитч и неоновые клинья (пересекающиеся полупрозрачные полосы)
        for _ in range(r.randint(4, 8)):
            y, bh = r.randint(0, int(h * 0.85)), r.randint(max(18, h // 22), max(50, h // 8))
            draw.rectangle([0, y, w, y + bh], fill=_pick_c(r, colors, mix_rgb, r.randint(110, 195)))
        for _ in range(r.randint(3, 6)):
            x, bw = r.randint(0, int(w * 0.85)), r.randint(max(18, w // 18), max(50, w // 7))
            draw.rectangle([x, 0, x + bw, h], fill=_pick_c(r, colors, mix_rgb, r.randint(100, 185)))
    elif mode == 5:
        # 6. Изогнутая дуга синхронизации (Curved Sync Drift) + неоновые лучи
        arc_y = int(h * r.uniform(0.2, 0.85))
        for k in range(r.randint(3, 6)):
            c = _pick_c(r, colors, mix_rgb, 240)
            y0 = arc_y + k * 14
            pts = [(x, int(y0 - math.sin((x / max(1, w)) * math.pi) * (h * 0.05))) for x in range(0, w + 20, 20)]
            draw.line(pts, fill=c, width=r.randint(3, 7))
    elif mode == 6:
        # 7. Белый CRT-снег + хроматические RGB-сдвиги по краям и строки разрыва
        snow = (np_rng.random((h // 3, w // 3)) > 0.93).astype(np.uint8) * 235
        s_im = Image.fromarray(snow, "L").resize((w, h), Image.Resampling.NEAREST)
        col_s = Image.new("RGBA", (w, h), _pick_c(r, colors, False, 255))
        col_s.putalpha(s_im)
        img = Image.alpha_composite(img, col_s)
        draw = ImageDraw.Draw(img, "RGBA")
        for _ in range(r.randint(6, 14)):
            ry = r.randint(0, h - 6)
            draw.line([(0, ry), (w, ry)], fill=(255, 255, 255, 235), width=r.randint(2, 5))
    else:
        # 8. Рамочный глитч с горизонтальными лучами и пиксельной сеткой в углу
        for _ in range(r.randint(6, 12)):
            ly = r.choice([r.randint(10, int(h * 0.22)), r.randint(int(h * 0.78), h - 10)])
            draw.line([(0, ly), (w, ly)], fill=_pick_c(r, colors, mix_rgb, 235), width=r.randint(2, 6))
        gx0, gy0 = r.choice([0, w // 2]), r.choice([0, h // 2])
        for gx in range(gx0, gx0 + w // 2, 10):
            draw.line([(gx, gy0), (gx, gy0 + h // 2)], fill=_pick_c(r, colors, mix_rgb, 135), width=2)
        for gy in range(gy0, gy0 + h // 2, 10):
            draw.line([(gx0, gy), (gx0 + w // 2, gy)], fill=_pick_c(r, colors, mix_rgb, 135), width=2)

    return img
