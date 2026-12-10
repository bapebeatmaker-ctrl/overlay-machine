
import math
import random
from PIL import Image, ImageDraw, ImageFilter


METAL_STYLES = [
    "Гофрированный профнастил",
    "Старая ржавая сталь",
    "Листовой металл и заклёпки",
    "Поцарапанная сталь",
    "Алюминиевые пластины",
    "Промышленная решётка",
    "Облупившаяся краска",
    "Металлические полосы",
    "Литой металл",
    "Сварные швы"
]


def _palette(colors):
    result = []
    for c in colors or []:
        try:
            result.append(tuple(max(0, min(255, int(v))) for v in c[:3]))
        except (TypeError, ValueError):
            pass

    if not result:
        result = [
            (145, 153, 162),
            (85, 95, 105),
            (190, 195, 200)
        ]

    while len(result) < 3:
        result.append(result[-1])

    return result[:3]


def _mix(a, b, t):
    return tuple(
        int(a[i] * (1 - t) + b[i] * t)
        for i in range(3)
    )


def _metal_piece(w, h, rng, palette, style, progress, is_anim):
    c1, c2, c3 = palette
    dark = _mix(c1, (12, 14, 18), 0.72)
    light = _mix(c2, (255, 255, 255), 0.55)
    rust = (135, 57, 25)

    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")

    base = _mix(c1, c2, 0.35)
    d.rectangle((0, 0, w, h), fill=(*base, 255))

    if style == 0:
        # Гофрированный профнастил.
        rib = max(18, w // 9)
        for x in range(-rib, w + rib, rib):
            d.polygon(
                [(x, 0), (x + rib // 3, 0),
                 (x + rib // 3, h), (x, h)],
                fill=(*light, 255)
            )
            d.polygon(
                [(x + rib // 3, 0), (x + rib * 2 // 3, 0),
                 (x + rib * 2 // 3, h), (x + rib // 3, h)],
                fill=(*dark, 255)
            )
            d.line(
                (x + rib // 3, 0, x + rib // 3, h),
                fill=(*light, 220), width=3
            )

        for _ in range(7):
            x, y = rng.randrange(w), rng.randrange(h)
            rr = rng.randint(8, max(9, min(w, h) // 12))
            d.arc(
                (x - rr, y - rr, x + rr, y + rr),
                190, 340, fill=(*light, 230), width=3
            )

    elif style == 1:
        # Ржавчина и глубокие сколы.
        for _ in range(max(12, w // 30)):
            x, y = rng.randrange(w), rng.randrange(h)
            rx = rng.randint(5, max(6, w // 14))
            ry = rng.randint(4, max(5, h // 12))
            d.ellipse(
                (x - rx, y - ry, x + rx, y + ry),
                fill=(*rust, rng.randint(130, 240))
            )
            d.ellipse(
                (x - rx // 2, y - ry // 2,
                 x + rx // 2, y + ry // 2),
                fill=(*dark, 180)
            )

        for _ in range(30):
            x, y = rng.randrange(w), rng.randrange(h)
            d.line(
                (x, y, x + rng.randint(-12, 12),
                 y + rng.randint(3, 25)),
                fill=(65, 36, 24, 180), width=2
            )

    elif style == 2:
        # Листовая сталь, сварка и заклёпки.
        gx = int(w * rng.uniform(0.3, 0.7))
        gy = int(h * rng.uniform(0.3, 0.7))

        d.line((gx, 0, gx, h), fill=(*dark, 255), width=8)
        d.line((gx - 3, 0, gx - 3, h), fill=(*light, 220), width=3)
        d.line((0, gy, w, gy), fill=(*dark, 255), width=8)
        d.line((0, gy - 3, w, gy - 3), fill=(*light, 220), width=3)

        radius = max(3, min(w, h) // 35)
        for y in range(12, h, max(20, h // 7)):
            for x in (gx, min(w - 1, gx + 1)):
                d.ellipse(
                    (x - radius, y - radius,
                     x + radius, y + radius),
                    fill=(*c3, 255),
                    outline=(*dark, 255), width=2
                )

        for x in range(15, w, max(25, w // 8)):
            d.ellipse(
                (x - radius, gy - radius,
                 x + radius, gy + radius),
                fill=(*light, 255),
                outline=(*dark, 255), width=2
            )

    elif style == 3:
        # Царапанная сталь.
        for _ in range(max(40, w // 5)):
            x, y = rng.randrange(w), rng.randrange(h)
            length = rng.randint(5, max(6, w // 8))
            d.line(
                (x, y, x + length, y + rng.randint(-4, 4)),
                fill=(*light, rng.randint(45, 200)),
                width=rng.randint(1, 3)
            )

        for _ in range(18):
            x, y = rng.randrange(w), rng.randrange(h)
            d.line(
                (x, y, x + rng.randint(-20, 20),
                 y + rng.randint(5, 25)),
                fill=(*dark, 170), width=2
            )

    elif style == 4:
        # Шлифованный алюминий.
        for y in range(0, h, max(2, h // 100)):
            alpha = rng.randint(30, 120)
            d.line(
                (0, y, w, y),
                fill=(*light if y % 2 else dark, alpha),
                width=1
            )

        for _ in range(8):
            x = rng.randrange(w)
            d.line(
                (x, 0, x + rng.randint(-12, 12), h),
                fill=(*light, 100), width=2
            )

    elif style == 5:
        # Промышленная решётка.
        step = max(12, min(w, h) // 7)
        for x in range(0, w + step, step):
            d.line((x, 0, x, h), fill=(*dark, 255), width=5)
            d.line((x - 2, 0, x - 2, h), fill=(*light, 230), width=2)

        for y in range(0, h + step, step):
            d.line((0, y, w, y), fill=(*dark, 255), width=5)
            d.line((0, y - 2, w, y - 2), fill=(*light, 230), width=2)

    elif style == 6:
        # Облупившаяся краска.
        d.rectangle((0, 0, w, h), fill=(*c2, 255))

        for _ in range(max(15, w // 20)):
            x, y = rng.randrange(w), rng.randrange(h)
            rx = rng.randint(5, max(6, w // 10))
            ry = rng.randint(4, max(5, h // 12))
            points = []
            for i in range(12):
                a = math.tau * i / 12
                scale = rng.uniform(0.65, 1.25)
                points.append((
                    int(x + math.cos(a) * rx * scale),
                    int(y + math.sin(a) * ry * scale)
                ))

            d.polygon(points, fill=(*rust, 255))
            d.line(
                points + [points[0]],
                fill=(*dark, 230), width=2
            )

        for _ in range(8):
            x, y = rng.randrange(w), rng.randrange(h)
            d.arc(
                (x - 20, y - 12, x + 20, y + 12),
                0, 180, fill=(*light, 180), width=2
            )

    elif style == 7:
        # Длинные металлические полосы.
        for i in range(12):
            y = int(i * h / 12)
            color = light if i % 2 == 0 else dark
            d.rectangle(
                (0, y, w, y + max(2, h // 30)),
                fill=(*color, 255)
            )
            d.line(
                (0, y, w, y),
                fill=(*light, 220), width=2
            )

    elif style == 8:
        # Литой металл с вмятинами.
        for _ in range(25):
            x, y = rng.randrange(w), rng.randrange(h)
            rx = rng.randint(5, max(6, w // 15))
            ry = rng.randint(4, max(5, h // 12))
            d.ellipse(
                (x - rx, y - ry, x + rx, y + ry),
                fill=(*dark, 90),
                outline=(*light, 170), width=2
            )

    else:
        # Сварные швы.
        for y in range(10, h, max(18, h // 8)):
            x0 = rng.randint(0, max(1, w // 4))
            x1 = rng.randint(3 * w // 4, max(3 * w // 4 + 1, w))
            d.line(
                (x0, y, x1, y),
                fill=(*dark, 255), width=6
            )
            d.line(
                (x0, y - 2, x1, y - 2),
                fill=(*light, 240), width=2
            )

            for x in range(x0, x1, max(5, w // 35)):
                d.ellipse(
                    (x - 2, y - 2, x + 2, y + 2),
                    fill=(*c3, 255)
                )

    # Общие мелкие металлические блики.
    for _ in range(max(10, w // 18)):
        x, y = rng.randrange(w), rng.randrange(h)
        d.line(
            (x, y, x + rng.randint(2, 12), y),
            fill=(*light, rng.randint(50, 180)),
            width=1
        )

    return img


def _make_mask(w, h, rng, style):
    mask = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(mask)

    if style == 0:
        # Рваный угол.
        corner = rng.randrange(4)
        cw = int(w * rng.uniform(0.35, 0.75))
        ch = int(h * rng.uniform(0.3, 0.7))

        if corner == 0:
            pts = [(0, 0), (cw, 0), (cw // 2, ch), (0, ch // 2)]
        elif corner == 1:
            pts = [(w, 0), (w - cw, 0), (w - cw // 2, ch), (w, ch // 2)]
        elif corner == 2:
            pts = [(0, h), (cw, h), (cw // 2, h - ch), (0, h - ch // 2)]
        else:
            pts = [(w, h), (w - cw, h), (w - cw // 2, h - ch), (w, h - ch // 2)]

        d.polygon(pts, fill=255)

    elif style == 1:
        # Диагональная полоса.
        y = rng.randint(0, max(0, h // 2))
        thickness = max(15, h // 3)
        d.polygon(
            [(-20, y), (w + 20, y + 20),
             (w + 20, y + thickness),
             (-20, y + thickness - 20)],
            fill=255
        )

    elif style == 2:
        # Боковая полоса.
        width = int(w * rng.uniform(0.25, 0.48))
        x = 0 if rng.random() < 0.5 else w - width
        d.rectangle((x, 0, x + width, h), fill=255)

    elif style == 3:
        # Центральный рваный фрагмент.
        cx, cy = w // 2, h // 2
        points = []
        for i in range(24):
            a = math.tau * i / 24
            scale = rng.uniform(0.75, 1.15)
            points.append((
                int(cx + math.cos(a) * w * 0.38 * scale),
                int(cy + math.sin(a) * h * 0.38 * scale)
            ))
        d.polygon(points, fill=255)

    else:
        # Несколько отдельных кусков.
        for _ in range(rng.randint(2, 4)):
            x, y = rng.randrange(w), rng.randrange(h)
            bw = rng.randint(max(8, w // 12), max(10, w // 3))
            bh = rng.randint(max(8, h // 12), max(10, h // 3))
            d.polygon(
                [(x, y), (x + bw, y + 3),
                 (x + bw - 8, y + bh), (x - 4, y + bh - 4)],
                fill=255
            )

    return mask


def draw_metal_overlay(w, h, rng, colors, progress=0.5, is_anim=False):
    w = max(1, int(w))
    h = max(1, int(h))

    # Состав композиции определяется seed и не меняется между кадрами.
    seed = rng.randint(1, 2**30)
    base_rng = random.Random(seed)

    palette = _palette(colors)
    style = base_rng.randrange(len(METAL_STYLES))
    count = base_rng.randint(1, 3)

    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))

    objects = []
    for i in range(count):
        pw = int(w * base_rng.uniform(0.32, 0.72))
        ph = int(h * base_rng.uniform(0.2, 0.48))

        if count == 1:
            cx, cy = w // 2, h // 2
        else:
            cx = base_rng.randint(0, w)
            cy = base_rng.randint(0, h)

        objects.append((
            pw, ph, cx, cy,
            base_rng.uniform(-45, 45),
            base_rng.randrange(5),
            base_rng.randint(0, 999999)
        ))

    p = max(0.0, min(1.0, float(progress)))

    for i, obj in enumerate(objects):
        pw, ph, cx, cy, rotation, mask_style, piece_seed = obj

        piece_rng = random.Random(piece_seed)

        piece = _metal_piece(
            pw, ph, piece_rng, palette,
            style, p, is_anim
        )

        mask = _make_mask(pw, ph, piece_rng, mask_style)
        piece.putalpha(mask)

        # Объёмная тень под металлом.
        shadow = Image.new("RGBA", (pw, ph), (12, 10, 8, 0))
        shadow.putalpha(mask.filter(ImageFilter.GaussianBlur(8)))

        shadow = shadow.rotate(
            rotation, expand=True,
            resample=Image.Resampling.BICUBIC
        )
        piece = piece.rotate(
            rotation, expand=True,
            resample=Image.Resampling.BICUBIC
        )

        # Лёгкое движение бликов, без смены композиции.
        if is_anim:
            shimmer = math.sin(p * math.tau * 2 + i) * 2
            dx = int(shimmer)
            dy = 0
        else:
            dx = dy = 0

        img.alpha_composite(
            shadow,
            (int(cx - shadow.width // 2 + dx + 6),
             int(cy - shadow.height // 2 + 7))
        )

        img.alpha_composite(
            piece,
            (int(cx - piece.width // 2 + dx),
             int(cy - piece.height // 2 + dy))
        )

    return img
