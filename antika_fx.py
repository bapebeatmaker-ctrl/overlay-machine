import random
from PIL import Image, ImageDraw

def _meander_h(draw, x0, x1, y0, step, sh, col, lw):
    draw.line([(x0, y0 - step // 2), (x1, y0 - step // 2)], fill=col, width=lw)
    pts = []
    x = x0 - step * 2 + (sh % (step * 2))
    while x < x1 + step * 2:
        pts += [(x, y0), (x + step, y0), (x + step, y0 + step), (x + step * 2, y0 + step), (x + step * 2, y0)]
        x += step * 2
    clipped = [(max(x0, min(x1, px)), py) for px, py in pts]
    if len(clipped) > 1:
        draw.line(clipped, fill=col, width=lw)

def _meander_v(draw, x0, y0, y1, step, dir_x, sh, col, lw):
    draw.line([(x0 + step * dir_x, y0), (x0 + step * dir_x, y1)], fill=col, width=lw)
    pts = []
    y = y0 - step * 2 + (sh % (step * 2))
    while y < y1 + step * 2:
        pts += [(x0, y), (x0, y + step), (x0 + step * dir_x, y + step), (x0 + step * dir_x, y + step * 2), (x0, y + step * 2)]
        y += step * 2
    clipped = [(px, max(y0, min(y1, py))) for px, py in pts]
    if len(clipped) > 1:
        draw.line(clipped, fill=col, width=lw)

def _zigzag_h(draw, x0, x1, y0, step, amp, sh, col, lw, double=True):
    pts = []
    period = step * 2
    x = x0 - period + (sh % period)
    while x <= x1 + period:
        pts += [(x, y0 - amp), (x + step, y0 + amp)]
        x += period
    clipped = [(max(x0, min(x1, px)), py) for px, py in pts]
    if len(clipped) > 1:
        draw.line(clipped, fill=col, width=lw)
        if double:
            draw.line([(px, py + lw * 3) for px, py in clipped], fill=col, width=lw)

def draw_antika_overlay(w, h, rng, colors, progress=0.5, is_anim=False):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")
    c1 = (*rng.choice(colors), 245)
    c2 = (*rng.choice(colors), 225)
    mode = rng.randint(0, 4)
    lw = max(4, min(w, h) // 160)
    step = max(36, min(w, h) // rng.randint(12, 18))
    p = min(max(float(progress), 0.0), 1.0)
    sh = int(p * step * 8) if is_anim else 0

    if mode == 0:
        # 1. Бегущие греческие меандры (верхний слева-направо, нижний справа-налево)
        _meander_h(draw, 0, w, int(h * 0.14), step, sh, c1, lw)
        _meander_h(draw, 0, w, int(h * 0.84), step, -sh, c2, lw)

    elif mode == 1:
        # 2. Античный треугольный фриз (верхний и нижний бегут навстречу друг другу)
        fh = int(step * 1.4)
        for idx_row, (cy, dir_s, col) in enumerate([(int(h * 0.16), 1, c1), (int(h * 0.84), -1, c2)]):
            draw.rectangle([0, cy - fh // 2 - lw, w, cy - fh // 2], fill=col)
            draw.rectangle([0, cy + fh // 2, w, cy + fh // 2 + lw], fill=col)
            period = (step // 2 + lw) * 2
            x = -period + ((sh * dir_s) % period)
            idx = 0
            while x < w + period:
                if idx % 2 == 0:
                    draw.polygon([(x, cy - fh // 2), (x + step, cy - fh // 2), (x + step // 2, cy + fh // 2)], fill=col)
                else:
                    draw.polygon([(x, cy + fh // 2), (x + step, cy + fh // 2), (x + step // 2, cy - fh // 2)], fill=col)
                x += step // 2 + lw
                idx += 1

    elif mode == 2:
        # 3. Сцепленные квадраты (верхний ряд слева-направо, нижний справа-налево)
        sq = int(step * 1.35)
        period = int(sq * 1.16)
        for cy, dir_s, col in [(int(h * 0.16), 1, c1), (int(h * 0.84), -1, c2)]:
            x = -period * 2 + ((sh * dir_s) % period)
            while x < w + period * 2:
                draw.rectangle([x, cy - sq // 2, x + sq, cy + sq // 2], outline=col, width=lw)
                draw.rectangle([x + int(sq * 0.58), cy - sq // 2, x + int(sq * 1.58), cy + sq // 2], outline=col, width=lw)
                x += period

    elif mode == 3:
        # 4. Полная античная рамка с живым движением по всем 4 сторонам!
        m = int(min(w, h) * 0.05)
        amp = max(14, step // 3)
        # Верх бежит слева направо (+sh), низ справа налево (-sh)
        _zigzag_h(draw, m, w - m, m + amp, step, amp, sh, c1, lw, double=True)
        _zigzag_h(draw, m, w - m, h - m - amp, step, amp, -sh, c2, lw, double=True)
        # Левый меандр бежит сверху вниз (+sh), правый снизу вверх (-sh)
        _meander_v(draw, m, m + amp * 2 + lw * 4, h - m - amp * 2 - lw * 4, step, 1, sh, c1, lw)
        _meander_v(draw, w - m, m + amp * 2 + lw * 4, h - m - amp * 2 - lw * 4, step, -1, -sh, c2, lw)

    else:
        # 5. Вертикальные боковые меандры (левый сверху-вниз, правый снизу-вверх)
        m = int(w * 0.06)
        _meander_v(draw, m, 0, h, step, 1, sh, c1, lw)
        _meander_v(draw, w - m, 0, h, step, -1, -sh, c2, lw)

    return img
