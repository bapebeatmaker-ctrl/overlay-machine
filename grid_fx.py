import random
from PIL import Image, ImageDraw

def draw_grid_overlay(w, h, rng, colors, progress=0.5, is_anim=False):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")
    c1 = (*rng.choice(colors), 240)
    c2 = (*rng.choice(colors), 165)
    mode = rng.randint(0, 3)  # 0=квадратная сетка, 1=прямоугольные блоки, 2=инженерная координатная, 3=диагональная решётка (рабица)
    lw = max(2, min(w, h) // 320)

    if mode == 0:
        # 1. Классическая чёткая квадратная сетка (Graph Grid)
        step = max(48, min(w, h) // rng.randint(10, 18))
        sx = int((progress * step * 2.0) % step) if is_anim else 0
        sy = int((progress * step * 1.5) % step) if is_anim else 0
        for x in range(-step + sx, w + step, step):
            draw.line([(x, 0), (x, h)], fill=c1, width=lw)
        for y in range(-step + sy, h + step, step):
            draw.line([(0, y), (w, y)], fill=c1, width=lw)

    elif mode == 1:
        # 2. Прямоугольная модульная сетка с акцентными квадратами
        cw = max(72, w // rng.randint(6, 10))
        ch = max(48, h // rng.randint(10, 16))
        sx = int((progress * cw) % cw) if is_anim else 0
        for x in range(-cw + sx, w + cw, cw):
            draw.line([(x, 0), (x, h)], fill=c1, width=lw + 1)
        for y in range(0, h + ch, ch):
            draw.line([(0, y), (w, y)], fill=c1, width=lw + 1)
        for ix, x in enumerate(range(-cw + sx, w, cw)):
            for iy, y in enumerate(range(0, h, ch)):
                r_loc = random.Random(rng.randint(1, 99999) + ix * 31 + iy * 53 + (int(progress * 6) if is_anim else 0))
                if r_loc.random() < 0.14:
                    draw.rectangle([x + lw * 2, y + lw * 2, x + cw - lw * 2, y + ch - lw * 2], fill=c2)

    elif mode == 2:
        # 3. Инженерная решётка с перекрестиями в узлах (Technical Cross-Grid)
        step = max(84, min(w, h) // rng.randint(7, 11))
        cr = max(8, step // 8)
        sy = int((progress * step * 1.5) % step) if is_anim else 0
        for x in range(step // 2, w, step):
            draw.line([(x, 0), (x, h)], fill=c2, width=max(1, lw))
        for y in range(-step + sy, h + step, step):
            draw.line([(0, y), (w, y)], fill=c2, width=max(1, lw))
            for x in range(step // 2, w, step):
                draw.line([(x - cr, y), (x + cr, y)], fill=c1, width=lw + 1)
                draw.line([(x, y - cr), (x, y + cr)], fill=c1, width=lw + 1)

    else:
        # 4. Строгая диагональная решётка (прямые линии без волн)
        step = max(64, min(w, h) // rng.randint(9, 15))
        sh = int((progress * step * 2.0) % step) if is_anim else 0
        for k in range(-h - step + sh, w + h + step, step):
            draw.line([(k, 0), (k - h, h)], fill=c1, width=lw)
            draw.line([(k, 0), (k + h, h)], fill=c1, width=lw)

    return img
