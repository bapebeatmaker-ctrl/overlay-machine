
import math
import random
from PIL import Image, ImageDraw, ImageFilter, ImageChops


WOOD_STYLES = [
    "Сосновая чешуйчатая кора",
    "Берёзовая береста",
    "Старый дуб",
    "Кора с мхом",
    "Древесина с сучком",
    "Рваная кора",
    "Тёмная лесная кора",
    "Слоистая кора",
    "Трещины и волокна",
    "Обломки древесины",
    "Диагональные полосы",
    "Крупные фрагменты"
]


def _palette(colors, rng):
    result = []
    for c in colors or []:
        try:
            result.append(tuple(max(0, min(255, int(v))) for v in c[:3]))
        except (TypeError, ValueError):
            pass

    if not result:
        result = [
            (115, 70, 43),
            (164, 112, 70),
            (75, 52, 37)
        ]

    while len(result) < 3:
        result.append(result[-1])

    return result[:3]


def _mix(a, b, amount):
    return tuple(
        int(a[i] * (1 - amount) + b[i] * amount)
        for i in range(3)
    )


def _shade(color, factor):
    return tuple(
        max(0, min(255, int(v * factor)))
        for v in color
    )


def _surface(w, h, palette, rng):
    """Создаёт неоднородную древесную поверхность с волокнами."""
    c1, c2, c3 = palette
    base = _mix(c1, c2, 0.4)

    img = Image.new("RGB", (w, h), base)
    px = img.load()

    for y in range(h):
        broad = math.sin(y / max(4, h / 12)) * 8

        for x in range(w):
            grain = rng.gauss(0, 7)
            variation = int(broad + grain)

            px[x, y] = tuple(
                max(0, min(255, base[k] + variation))
                for k in range(3)
            )

    return img.convert("RGBA")


def _draw_fibers(d, w, h, rng, light, dark, amount=80):
    for _ in range(amount):
        x = rng.randrange(w)
        y = rng.randrange(h)
        length = rng.randint(4, max(5, w // 5))
        bend = rng.randint(-5, 5)

        if rng.random() < 0.5:
            color = (*light, rng.randint(35, 135))
        else:
            color = (*dark, rng.randint(40, 145))

        d.line(
            (x, y, x + length, y + bend),
            fill=color,
            width=rng.choice([1, 1, 2])
        )


def _draw_cracks(d, w, h, rng, light, dark, amount=18):
    for _ in range(amount):
        x = rng.randrange(w)
        y = rng.randrange(h)
        length = rng.randint(max(10, h // 12), max(15, h // 2))

        points = [(x, y)]
        current_x = x
        current_y = y

        for _ in range(rng.randint(3, 8)):
            current_x += rng.randint(-5, 5)
            current_y += max(2, length // 5)
            points.append((current_x, current_y))

        d.line(
            points,
            fill=(*dark, rng.randint(120, 225)),
            width=rng.randint(1, 4)
        )

        if rng.random() < 0.65:
            shifted = [(px + 2, py) for px, py in points]
            d.line(
                shifted,
                fill=(*light, rng.randint(55, 145)),
                width=1
            )


def _draw_bark_piece(w, h, rng, palette, style):
    c1, c2, c3 = palette

    dark = _shade(_mix(c1, (15, 10, 7), 0.65), 0.8)
    light = _mix(c2, (255, 255, 255), 0.35)
    middle = _mix(c1, c2, rng.uniform(0.3, 0.65))

    img = _surface(w, h, palette, rng)
    d = ImageDraw.Draw(img, "RGBA")

    # Неровная форма куска коры.
    points = []

    for i in range(17):
        x = int(i * w / 16)
        y = rng.randint(0, max(2, int(h * 0.12)))
        points.append((x, y))

    for i in range(16, -1, -1):
        x = int(i * w / 16)
        y = h - rng.randint(0, max(2, int(h * 0.12)))
        points.append((x, y))

    # Краевой рельеф и основа.
    d.polygon(
        [(x + 4, y + 6) for x, y in points],
        fill=(*dark, 190)
    )
    d.polygon(
        points,
        fill=(*middle, 255),
        outline=(*dark, 255)
    )

    if style == 0:
        # Сосновая кора: отдельные чешуйчатые пластины.
        rows = max(3, h // 35)

        for row in range(rows):
            y = int((row + 0.5) * h / rows)

            for x in range(-20, w, max(28, w // 7)):
                xx = x + rng.randint(-12, 12)
                yy = y + rng.randint(-8, 8)
                ww = rng.randint(max(15, w // 12), max(25, w // 5))
                hh = rng.randint(max(8, h // 16), max(12, h // 7))

                color = _mix(c1, c2, rng.random())

                shape = [
                    (xx, yy),
                    (xx + ww, yy - 3),
                    (xx + ww - 7, yy + hh),
                    (xx + 5, yy + hh + 5)
                ]

                d.polygon(
                    [(px + 2, py + 3) for px, py in shape],
                    fill=(*dark, 170)
                )
                d.polygon(
                    shape,
                    fill=(*color, 255),
                    outline=(*dark, 230)
                )
                d.line(
                    (xx + 4, yy + 3, xx + ww - 5, yy + 1),
                    fill=(*light, 180),
                    width=max(1, h // 120)
                )
                d.line(
                    (xx + 5, yy + hh, xx + ww - 7, yy + hh - 2),
                    fill=(*dark, 150),
                    width=2
                )

    elif style == 1:
        # Береста: светлые слои и тёмные чечевички.
        d.rectangle((0, 0, w, h), fill=(0, 0, 0, 0))

        for _ in range(max(20, w // 7)):
            x = rng.randint(0, w)
            y = rng.randint(0, h)
            length = rng.randint(max(8, w // 20), max(12, w // 5))
            thickness = rng.randint(2, max(3, h // 35))

            d.ellipse(
                (x, y, x + length, y + thickness),
                fill=(*dark, rng.randint(130, 230))
            )

        for _ in range(max(5, w // 25)):
            x = rng.randint(0, w)
            y = rng.randint(0, h)

            d.line(
                (x, y, x + rng.randint(-12, 12), y + rng.randint(10, 40)),
                fill=(*light, 190),
                width=2
            )

        _draw_fibers(d, w, h, rng, light, dark, 45)

    elif style == 2:
        # Старый дуб: глубокие продольные борозды.
        spacing = max(9, w // 15)

        for x in range(-spacing, w + spacing, spacing):
            pts = []

            for y in range(0, h + 20, max(8, h // 15)):
                pts.append((x + rng.randint(-7, 7), y))

            d.line(
                pts,
                fill=(*dark, 235),
                width=rng.randint(3, 9)
            )
            d.line(
                [(px + 3, py) for px, py in pts],
                fill=(*light, 160),
                width=rng.randint(1, 4)
            )

        _draw_cracks(d, w, h, rng, light, dark, 12)

    elif style == 3:
        # Кора с мхом.
        for _ in range(max(8, w // 35)):
            x = rng.randint(0, w)
            y = rng.randint(0, h)
            rx = rng.randint(8, max(9, w // 12))
            ry = rng.randint(5, max(6, h // 8))

            moss = _mix(c3, (60, 115, 40), 0.35)

            d.ellipse(
                (x-rx, y-ry, x+rx, y+ry),
                fill=(*moss, rng.randint(150, 225))
            )

            for _ in range(8):
                xx = x + rng.randint(-rx, rx)
                yy = y + rng.randint(-ry, ry)
                d.ellipse(
                    (xx, yy, xx+3, yy+3),
                    fill=(*light, 140)
                )

        _draw_cracks(d, w, h, rng, light, dark, 12)

    elif style == 4:
        # Сучок и годовые кольца.
        center_x = rng.randint(w // 4, max(w // 4 + 1, 3 * w // 4))
        center_y = rng.randint(h // 4, max(h // 4 + 1, 3 * h // 4))

        for i in range(9):
            rx = max(3, w // 18 + i * w // 30)
            ry = max(3, h // 18 + i * h // 25)

            d.ellipse(
                (center_x-rx, center_y-ry,
                 center_x+rx, center_y+ry),
                outline=(*dark, 220),
                width=max(1, h // 100)
            )

        _draw_fibers(d, w, h, rng, light, dark, 100)

    elif style == 5:
        # Рваная кора: глубокие трещины и отслоения.
        _draw_cracks(d, w, h, rng, light, dark, 35)

        for _ in range(12):
            x = rng.randrange(w)
            y = rng.randrange(h)
            rx = rng.randint(5, max(6, w // 14))
            ry = rng.randint(4, max(5, h // 12))

            d.arc(
                (x-rx, y-ry, x+rx, y+ry),
                170, 350,
                fill=(*light, 180),
                width=2
            )

    elif style == 6:
        # Тёмная лесная кора.
        _draw_cracks(d, w, h, rng, light, dark, 30)
        _draw_fibers(d, w, h, rng, light, dark, 130)

        for _ in range(35):
            x = rng.randrange(w)
            y = rng.randrange(h)
            r = rng.randint(1, 5)

            d.ellipse(
                (x-r, y-r, x+r, y+r),
                fill=(8, 7, 5, rng.randint(40, 120))
            )

    elif style == 7:
        # Слоистая кора с приподнятыми краями.
        for y in range(0, h, max(12, h // 9)):
            offset = rng.randint(-8, 8)
            height = rng.randint(5, max(6, h // 12))

            d.polygon(
                [
                    (0, y + offset),
                    (w, y + offset - 3),
                    (w, y + height),
                    (0, y + height + 5)
                ],
                fill=(*dark, 115)
            )

            d.line(
                (0, y + offset, w, y + offset - 3),
                fill=(*light, 180),
                width=2
            )

        _draw_fibers(d, w, h, rng, light, dark, 70)

    elif style == 8:
        # Сеть трещин и волокон.
        _draw_cracks(d, w, h, rng, light, dark, 45)
        _draw_fibers(d, w, h, rng, light, dark, 150)

    elif style == 9:
        # Обломки древесины.
        for _ in range(14):
            x = rng.randrange(w)
            y = rng.randrange(h)
            length = rng.randint(10, max(11, w // 4))
            height = rng.randint(4, max(5, h // 10))

            points = [
                (x, y),
                (x + length, y + rng.randint(-3, 3)),
                (x + length - 5, y + height),
                (x + 3, y + height + 3)
            ]

            d.polygon(
                points,
                fill=(*_mix(c1, c2, rng.random()), 220),
                outline=(*dark, 200)
            )

            d.line(
                (x+3, y+2, x+length-5, y),
                fill=(*light, 180),
                width=2
            )

    elif style == 10:
        # Диагональные волокна.
        for x in range(-h, w, max(8, w // 25)):
            d.line(
                (x, 0, x + h, h),
                fill=(*dark, rng.randint(55, 130)),
                width=rng.randint(1, 4)
            )

            d.line(
                (x-2, 0, x+h-2, h),
                fill=(*light, rng.randint(35, 105)),
                width=1
            )

    else:
        # Крупные древесные пластины.
        for _ in range(12):
            x = rng.randrange(w)
            y = rng.randrange(h)
            rx = rng.randint(10, max(11, w // 6))
            ry = rng.randint(5, max(6, h // 8))

            points = []

            for i in range(7):
                a = math.tau * i / 7
                scale = rng.uniform(0.7, 1.15)
                points.append((
                    int(x + math.cos(a) * rx * scale),
                    int(y + math.sin(a) * ry * scale)
                ))

            d.polygon(
                [(px+3, py+4) for px, py in points],
                fill=(*dark, 150)
            )
            d.polygon(
                points,
                fill=(*_mix(c1, c2, rng.random()), 240),
                outline=(*dark, 230)
            )

            d.line(
                points[:4],
                fill=(*light, 150),
                width=2
            )

    # Общие волокна и мелкие дефекты.
    _draw_fibers(d, w, h, rng, light, dark, max(25, w // 5))

    return img


def _make_mask(w, h, rng, style):
    mask = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(mask)

    if style == 0:
        corner = rng.randrange(4)
        cw = int(w * rng.uniform(0.3, 0.75))
        ch = int(h * rng.uniform(0.25, 0.65))

        if corner == 0:
            pts = [(0, 0), (cw, 0), (cw//2, ch), (0, ch//2)]
        elif corner == 1:
            pts = [(w, 0), (w-cw, 0), (w-cw//2, ch), (w, ch//2)]
        elif corner == 2:
            pts = [(0, h), (cw, h), (cw//2, h-ch), (0, h-ch//2)]
        else:
            pts = [(w, h), (w-cw, h), (w-cw//2, h-ch), (w, h-ch//2)]

        d.polygon(pts, fill=255)

    elif style == 1:
        y1 = rng.randint(0, max(0, h//2))
        thickness = max(20, h//4)

        d.polygon(
            [
                (-20, y1),
                (w+20, y1+rng.randint(-30, 30)),
                (w+20, y1+thickness+rng.randint(-30, 30)),
                (-20, y1+thickness)
            ],
            fill=255
        )

    elif style == 2:
        width = int(w * rng.uniform(0.2, 0.48))
        x = 0 if rng.random() < 0.5 else w-width
        d.rectangle((x, 0, x+width, h), fill=255)

    elif style == 3:
        cx = rng.randint(w//4, max(w//4, 3*w//4))
        cy = rng.randint(h//4, max(h//4, 3*h//4))
        rx = max(10, w//3)
        ry = max(10, h//3)

        points = []

        for i in range(24):
            a = math.tau * i / 24
            scale = rng.uniform(0.72, 1.15)

            points.append((
                int(cx + math.cos(a)*rx*scale),
                int(cy + math.sin(a)*ry*scale)
            ))

        d.polygon(points, fill=255)

    else:
        for _ in range(rng.randint(2, 4)):
            x = rng.randint(0, w)
            y = rng.randint(0, h)
            bw = rng.randint(max(8, w//12), max(12, w//3))
            bh = rng.randint(max(8, h//12), max(12, h//3))

            d.polygon(
                [
                    (x, y),
                    (x+bw, y+4),
                    (x+bw-8, y+bh),
                    (x-5, y+bh-4)
                ],
                fill=255
            )

    return mask.filter(ImageFilter.GaussianBlur(0.6))


def draw_wood_overlay(w, h, rng, progress=0.5, is_anim=False, colors=None):
    w = max(1, int(w))
    h = max(1, int(h))

    base_seed = rng.randint(1, 2**30)
    composition_rng = random.Random(base_seed)

    palette = _palette(colors, composition_rng)
    style = composition_rng.randrange(len(WOOD_STYLES))

    canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    count = composition_rng.randint(1, 3)

    objects = []

    for i in range(count):
        pw = max(20, int(w * composition_rng.uniform(0.32, 0.72)))
        ph = max(20, int(h * composition_rng.uniform(0.20, 0.48)))

        if count == 1:
            cx, cy = w//2, h//2
        else:
            cx = composition_rng.randint(0, w)
            cy = composition_rng.randint(0, h)

        objects.append((
            pw, ph, cx, cy,
            composition_rng.uniform(-45, 45),
            composition_rng.randrange(5),
            composition_rng.randint(0, 999999)
        ))

    p = max(0.0, min(1.0, float(progress)))

    for i, obj in enumerate(objects):
        pw, ph, cx, cy, rotation, mask_style, piece_seed = obj

        piece_rng = random.Random(piece_seed)

        piece = _draw_bark_piece(
            pw, ph, piece_rng, palette, style
        )

        mask = _make_mask(pw, ph, piece_rng, mask_style)
        piece.putalpha(mask)

        # Объёмная тень под куском коры.
        shadow = Image.new("RGBA", (pw, ph), (18, 11, 7, 0))
        shadow.putalpha(
            mask.filter(ImageFilter.GaussianBlur(
                max(4, min(pw, ph)//18)
            ))
        )

        shadow = shadow.rotate(
            rotation,
            expand=True,
            resample=Image.Resampling.BICUBIC
        )

        piece = piece.rotate(
            rotation,
            expand=True,
            resample=Image.Resampling.BICUBIC
        )

        if is_anim:
            phase = p * math.tau + i * 1.7
            dx = int(math.sin(phase) * 2)
            dy = int(math.cos(phase) * 2)
        else:
            dx = dy = 0

        canvas.alpha_composite(
            shadow,
            (
                int(cx-shadow.width//2+dx+6),
                int(cy-shadow.height//2+dy+7)
            )
        )

        canvas.alpha_composite(
            piece,
            (
                int(cx-piece.width//2+dx),
                int(cy-piece.height//2+dy)
            )
        )

    return canvas
