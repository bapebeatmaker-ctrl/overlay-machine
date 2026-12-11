import math, random
from PIL import Image, ImageDraw

def _make_tape_strip(length, width, style, user_col, rng, stick_frac=1.0):
    pad_x, pad_y = 16, 12
    tile = Image.new("RGBA", (length + pad_x * 2, width + pad_y * 2), (0, 0, 0, 0))
    td = ImageDraw.Draw(tile, "RGBA")

    vis_len = max(8, int(length * stick_frac))
    x0, y0 = pad_x, pad_y
    x1, y1 = pad_x + vis_len, pad_y + width

    tooth = max(4, width // 11)
    l_pts = [(x0 + (tooth if i % 2 else 0), y) for i, y in enumerate(range(y0, y1 + tooth, tooth))]
    r_pts = list(reversed([(x1 - (tooth if i % 2 else 0), y) for i, y in enumerate(range(y0, y1 + tooth, tooth))]))

    # Мягкая тень под полосой
    td.polygon([(px + 3, py + 4) for px, py in (l_pts + r_pts)], fill=(0, 0, 0, 75))

    if style == 0:
        # 1. Алюминиевый металлизированный фольгированный скотч (зеркальный градиент + блики + микро-складки фольги)
        mask = Image.new("L", tile.size, 0)
        ImageDraw.Draw(mask).polygon(l_pts + r_pts, fill=245)
        foil = Image.new("RGBA", tile.size, (0, 0, 0, 0))
        fd = ImageDraw.Draw(foil, "RGBA")
        for x in range(x0, x1 + 1):
            t = (x - x0) / max(1, length)
            shine = math.sin(t * math.pi * 3.2 + 0.6) * 0.5 + 0.5
            v = int(172 + shine * 78)
            fd.line([(x, y0), (x, y1)], fill=(v, min(255, v + 4), min(255, v + 10), 255))
        # Мелкие поперечные заломы фольги
        for _ in range(max(12, vis_len // 18)):
            fx = rng.randint(x0 + 4, max(x0 + 5, x1 - 4))
            fd.line([(fx, y0), (fx + rng.randint(-4, 4), y1)], fill=(255, 255, 255, rng.randint(60, 140)), width=1)
            fd.line([(fx + 2, y0), (fx + 2 + rng.randint(-4, 4), y1)], fill=(115, 122, 132, rng.randint(50, 110)), width=1)
        # Продольные металлические блики
        for _ in range(max(4, width // 9)):
            ly = rng.randint(y0 + 3, max(y0 + 4, y1 - 3))
            fd.line([(x0 + 3, ly), (x1 - 3, ly)], fill=(255, 255, 255, 175), width=rng.randint(1, 2))
        foil.putalpha(mask)
        tile = Image.alpha_composite(tile, foil)
        td = ImageDraw.Draw(tile, "RGBA")
        td.line([(x0 + 1, y0 + 1), (x1 - 1, y0 + 1)], fill=(255, 255, 255, 235), width=2)
        td.line([(x0 + 1, y1 - 1), (x1 - 1, y1 - 1)], fill=(110, 118, 128, 220), width=2)
        return tile

    elif style == 1:  # Малярный крепированный бумажный скотч
        base, hi, sh, alpha = (234, 226, 206), (252, 248, 236), (168, 158, 138), 235
    elif style == 2:  # Прозрачный глянцевый канцелярский скотч
        base, hi, sh, alpha = (224, 232, 240), (255, 255, 255), (150, 162, 174), 135
    elif style == 3:  # Армированный сантехнический скотч (Duct Tape с сеткой)
        base, hi, sh, alpha = (56, 60, 68), (132, 138, 148), (22, 24, 28), 245
    elif style == 4:  # Цветной упаковочный скотч (в цвет пользователя)
        base = user_col
        hi = tuple(min(255, c + 55) for c in user_col)
        sh = tuple(max(0, c - 65) for c in user_col)
        alpha = 230
    else:             # Чёрный матовый гаффер / изолента
        base, hi, sh, alpha = (24, 26, 30), (78, 82, 90), (10, 11, 14), 248

    td.polygon(l_pts + r_pts, fill=(*base, alpha))

    if style == 3:
        # Тканевая армирующая сетка для Duct Tape
        for gx in range(x0 + 6, x1 - 4, 8):
            td.line([(gx, y0 + 2), (gx, y1 - 2)], fill=(*hi, 90), width=1)
        for gy in range(y0 + 5, y1 - 3, 7):
            td.line([(x0 + 3, gy), (x1 - 3, gy)], fill=(*hi, 90), width=1)

    for _ in range(max(5, width // 7)):
        ly = rng.randint(y0 + 3, max(y0 + 4, y1 - 3))
        td.line([(x0 + 5, ly), (x1 - 5, ly)], fill=(*hi, min(255, alpha + 20)), width=rng.randint(1, 3))
    td.line([(x0 + 2, y0 + 1), (x1 - 2, y0 + 1)], fill=(*hi, min(255, alpha + 25)), width=2)
    td.line([(x0 + 2, y1 - 1), (x1 - 2, y1 - 1)], fill=(*sh, min(255, alpha + 15)), width=2)
    return tile

def draw_tape_overlay(w, h, rng, colors, progress=0.5, is_anim=False):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    mode = rng.choices([0, 1, 2], weights=[40, 35, 25])[0]
    count = 1 if mode == 0 else (rng.randint(2, 3) if mode == 1 else rng.randint(4, 6))
    p = min(max(float(progress), 0.0), 1.0)

    for i in range(count):
        # Алюминиевый скотч (0) выпадает чаще всего (~35%), остальные 5 видов — равномерно
        style = rng.choices([0, 1, 2, 3, 4, 5], weights=[35, 15, 14, 14, 12, 10])[0]
        col = rng.choice(colors)
        vertical = (rng.random() > 0.75)
        full_span = (rng.random() > 0.45)

        if vertical:
            length = int(h * rng.uniform(0.92, 1.06)) if full_span else int(h * rng.uniform(0.32, 0.78))
            width = rng.randint(max(32, w // 24), max(125, w // 7))
            cx = int(w * (0.5 if count == 1 and rng.random() > 0.5 else rng.uniform(0.14, 0.86)))
            cy = h // 2 if full_span else int(h * rng.uniform(0.22, 0.78))
        else:
            length = int(w * rng.uniform(0.92, 1.06)) if full_span else int(w * rng.uniform(0.35, 0.85))
            width = rng.randint(max(32, h // 32), max(145, h // 10))
            cx = w // 2 if full_span else int(w * rng.uniform(0.20, 0.80))
            cy = int(h * (0.5 if count == 1 and rng.random() > 0.5 else rng.uniform(0.14, 0.86)))

        if is_anim:
            t_start = i * (0.52 / max(1, count))
            t_dur = 0.34
            if p < t_start:
                continue
            local_t = min(1.0, (p - t_start) / t_dur)
            stick_frac = 1.0 - (1.0 - local_t) ** 2.6
        else:
            stick_frac = 1.0

        strip = _make_tape_strip(length, width, style, col, rng, stick_frac=stick_frac)
        if rng.random() > 0.5:
            strip = strip.transpose(Image.Transpose.FLIP_LEFT_RIGHT)

        base_ang = 90 if vertical else 0
        jitter_ang = rng.uniform(-3.5, 3.5)
        rot = strip.rotate(base_ang + jitter_ang, expand=True, resample=Image.Resampling.BICUBIC)
        img.alpha_composite(rot, (cx - rot.width // 2, cy - rot.height // 2))

    return img
