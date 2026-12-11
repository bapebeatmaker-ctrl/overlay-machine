import math, random
from PIL import Image, ImageDraw

def _meander_line(draw, x0, y0, length, step, col, lw):
    pts = [(x0, y0)]
    x = x0
    while x < x0 + length:
        pts += [(x + step, y0), (x + step, y0 + step), (x + step * 2, y0 + step), (x + step * 2, y0)]
        x += step * 2
    draw.line(pts, fill=col, width=lw)

def _zigzag_line(draw, x0, y0, length, step, amp, col, lw, double=False):
    pts = []
    x = x0
    up = True
    while x <= x0 + length + step:
        pts.append((x, y0 - amp if up else y0 + amp))
        up = not up
        x += step
    draw.line(pts, fill=col, width=lw)
    if double:
        draw.line([(px, py + lw * 3) for px, py in pts], fill=col, width=lw)

def draw_antika_overlay(w, h, rng, colors, progress=0.5, is_anim=False):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")
    c1 = (*rng.choice(colors), 245)
    c2 = (*rng.choice(colors), 215)
    mode = rng.randint(0, 4)
    lw = max(4, min(w, h) // 160)
    step = max(36, min(w, h) // rng.randint(12, 18))
    sh = int((progress * step * 4) % (step * 2)) if is_anim else 0

    if mode == 0:
        # 1. Классический греческий меандр с верхней направляющей линией
        for cy in ([h // 2] if rng.random() > 0.45 else [int(h * 0.22), int(h * 0.78)]):
            draw.line([(0, cy - step // 2), (w, cy - step // 2)], fill=c1, width=lw)
            _meander_line(draw, -step * 2 + sh, cy, w + step * 4, step, c1, lw)

    elif mode == 1:
        # 2. Античный треугольный фриз с заполнением (как на 2-м фото)
        cy = h // 2 if rng.random() > 0.45 else int(h * 0.25)
        fh = int(step * 1.4)
        draw.rectangle([0, cy - fh // 2 - lw, w, cy - fh // 2], fill=c1)
        draw.rectangle([0, cy + fh // 2, w, cy + fh // 2 + lw], fill=c1)
        x = -step * 2 + sh
        idx = 0
        while x < w + step * 2:
            if idx % 2 == 0:
                draw.polygon([(x, cy - fh // 2), (x + step, cy - fh // 2), (x + step // 2, cy + fh // 2)], fill=c1)
            else:
                draw.polygon([(x, cy + fh // 2), (x + step, cy + fh // 2), (x + step // 2, cy - fh // 2)], fill=c1)
            x += step // 2 + lw
            idx += 1

    elif mode == 2:
        # 3. Перекрывающиеся сцепленные квадраты (как на 3-м фото)
        cy = h // 2 if rng.random() > 0.45 else int(h * 0.75)
        sq = int(step * 1.35)
        x = -sq * 2 + sh
        while x < w + sq * 2:
            draw.rectangle([x, cy - sq // 2, x + sq, cy + sq // 2], outline=c1, width=lw)
            draw.rectangle([x + int(sq * 0.58), cy - sq // 2, x + int(sq * 1.58), cy + sq // 2], outline=c1, width=lw)
            x += int(sq * 1.16)

    elif mode == 3:
        # 4. Полная античная рамка по периметру (зигзаг сверху/снизу + меандр по бокам, как на 4-м фото)
        m = int(min(w, h) * 0.06)
        amp = max(14, step // 3)
        _zigzag_line(draw, m, m + amp, w - m * 2, step, amp, c1, lw, double=True)
        _zigzag_line(draw, m, h - m - amp, w - m * 2, step, amp, c1, lw, double=True)
        # Левый и правый вертикальный меандр
        for sx, dir_x in [(m, 1), (w - m, -1)]:
            draw.line([(sx + step * dir_x, m), (sx + step * dir_x, h - m)], fill=c1, width=lw)
            pts = [(sx, m)]
            y = m
            while y < h - m - step:
                pts += [(sx, y + step), (sx + step * dir_x, y + step), (sx + step * dir_x, y + step * 2), (sx, y + step * 2)]
                y += step * 2
            draw.line(pts, fill=c1, width=lw)

    else:
        # 5. Пилообразный геометрический бордюр с верхней линией (как на 5-м фото)
        cy = h // 2 if rng.random() > 0.45 else int(h * 0.25)
        draw.line([(0, cy - step // 2), (w, cy - step // 2)], fill=c1, width=lw)
        pts = []
        x = -step * 2 + sh
        while x < w + step * 2:
            pts += [(x, cy), (x + step // 2, cy), (x + step, cy + int(step * 0.9)), (x + int(step * 1.5), cy)]
            x += int(step * 1.5)
        draw.line(pts, fill=c1, width=lw)

    return img
