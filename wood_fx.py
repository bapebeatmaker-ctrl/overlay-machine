
import math
import random
from PIL import Image, ImageDraw, ImageFilter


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


def _draw_bark_piece(w, h, rng, palette, style):
    c1, c2, c3 = palette
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")

    dark = _mix(c1, (15, 12, 9), 0.65)
    light = _mix(c2, (255, 255, 255), 0.25)

    # Основная форма фрагмента с рваными краями.
    points = []
    for i in range(13):
        x = int(i * w / 12)
        y = rng.randint(0, max(2, int(h * 0.12)))
        points.append((x, y))

    for i in range(12, -1, -1):
        x = int(i * w / 12)
        y = h - rng.randint(0, max(2, int(h * 0.12)))
        points.append((x, y))

    shadow = [(x + 5, y + 7) for x, y in points]
    d.polygon(shadow, fill=(*dark, 210))

    base = _mix(c1, c2, rng.uniform(0.25, 0.65))
    d.polygon(points, fill=(*base, 255), outline=(*dark, 255))

    if style == 0:
        # Крупные чешуйчатые пластины сосновой коры.
        rows = max(3, h // 35)
        for row in range(rows):
            y = int((row + 0.5) * h / rows)
            for x in range(-20, w, max(35, w // 7)):
                ww = rng.randint(max(15, w // 12), max(25, w // 5))
                hh = rng.randint(max(8, h // 16), max(12, h // 7))
                xx = x + rng.randint(-12, 12)
                yy = y + rng.randint(-8, 8)
                d.polygon(
                    [(xx, yy), (xx + ww, yy - 3),
                     (xx + ww - 7, yy + hh),
                     (xx + 5, yy + hh + 5)],
                    fill=(*_mix(c1, c2, rng.random()), 255),
                    outline=(*dark, 230)
                )
                d.line(
                    (xx + 4, yy + 3, xx + ww - 5, yy + 1),
                    fill=(*light, 170),
                    width=max(1, h // 120)
                )

    elif style == 1:
        # Берёзовая кора и тёмные чечевички.
        d.rectangle((0, 0, w, h), fill=(0, 0, 0, 0))
        for _ in range(max(20, w // 8)):
            x = rng.randint(0, w)
            y = rng.randint(0, h)
            length = rng.randint(max(8, w // 20), max(12, w // 5))
            thickness = rng.randint(2, max(3, h // 35))
            d.ellipse(
                (x, y, x + length, y + thickness),
                fill=(*dark, rng.randint(150, 245))
            )
        for _ in range(max(5, w // 30)):
            x = rng.randint(0, w)
            y = rng.randint(0, h)
            d.line(
                (x, y, x + rng.randint(-12, 12), y + rng.randint(10, 40)),
                fill=(*light, 170),
                width=2
            )

    elif style == 2:
        # Дубовые продольные борозды.
        spacing = max(9, w // 15)
        for x in range(-spacing, w + spacing, spacing):
            pts = []
            for y in range(0, h + 20, max(8, h // 15)):
                pts.append((x + rng.randint(-7, 7), y))
            d.line(pts, fill=(*dark, 245), width=r.randint(3, 9))
            d.line(
                [(px + 3, py) for px, py in pts],
                fill=(*light, 150),
                width=r.randint(1, 4)
            )

    elif style == 3:
        # Моховые пятна.
        for _ in range(max(8, w // 35)):
            x = rng.randint(0, w)
            y = rng.randint(0, h)
            rx = rng.randint(8, max(9, w // 12))
            ry = rng.randint(5, max(6, h // 8))
            moss = _mix(c3, (60, 115, 40), 0.35)
            d.ellipse(
                (x - rx, y - ry, x + rx, y + ry),
                fill=(*moss, rng.randint(170, 245))
            )
            for _ in range(5):
                xx = x + rng.randint(-rx, rx)
                yy = y + rng.randint(-ry, ry)
                d.ellipse((xx, yy, xx + 3, yy + 3),
                          fill=(*light, 150))

    elif style == 4:
        # Древесные волокна и сучок.
        center_x = rng.randint(w // 4, max(w // 4 + 1, 3 * w // 4))
        center_y = rng.randint(h // 4, max(h // 4 + 1, 3 * h // 4))
        for i in range(8):
            rx = max(3, w // 18 + i * w // 30)
            ry = max(3, h // 18 + i * h // 25)
            d.ellipse(
                (center_x - rx, center_y - ry,
                 center_x + rx, center_y + ry),
                outline=(*dark, 210),
                width=max(1, h // 100)
            )
        for _ in range(max(10, w // 20)):
            y = rng.randint(0, h)
            d.line(
                (0, y, w, y + rng.randint(-8, 8)),
                fill=(*light, rng.randint(35, 120)),
                width=1
            )

    else:
        # Трещины, слои и волокна.
        for _ in range(max(12, w // 15)):
            x = rng.randint(0, w)
            y = rng.randint(0, h)
            length = rng.randint(max(10, h // 10), max(15, h // 2))
            d.line(
                (x, y, x + rng.randint(-10, 10), y + length),
                fill=(*dark, rng.randint(130, 230)),
                width=rng.randint(1, 4)
            )

    # Светлые рваные волокна по краям.
    for _ in range(max(8, w // 18)):
        x = rng.randint(0, w)
        y = rng.choice([rng.randint(0, 5), rng.randint(max(0, h - 5), h)])
        d.line(
            (x, y, x + rng.randint(-8, 8), y + rng.randint(-5, 5)),
            fill=(*light, rng.randint(100, 210)),
            width=1
        )

    return img


def _make_mask(w, h, rng, style):
    mask = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(mask)

    if style == 0:
        # Угловой фрагмент.
        corner = rng.choice([0, 1, 2, 3])
        cw = int(w * rng.uniform(0.3, 0.75))
        ch = int(h * rng.uniform(0.25, 0.65))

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
        # Диагональная рваная полоса.
        y1 = rng.randint(0, max(0, h // 2))
        thickness = max(20, h // 4)
        y2 = y1 + thickness
        d.polygon(
            [(-20, y1), (w + 20, y1 + rng.randint(-30, 30)),
             (w + 20, y2 + rng.randint(-30, 30)), (-20, y2)],
            fill=255
        )

    elif style == 2:
        # Боковая полоса.
        side = rng.choice([0, 1])
        width = int(w * rng.uniform(0.2, 0.48))
        x = 0 if side == 0 else w - width
        d.rectangle((x, 0, x + width, h), fill=255)

    elif style == 3:
        # Отдельный рваный кусок.
        cx = rng.randint(w // 4, max(w // 4, 3 * w // 4))
        cy = rng.randint(h // 4, max(h // 4, 3 * h // 4))
        rx = max(10, w // 3)
        ry = max(10, h // 3)
        points = []
        for i in range(20):
            a = math.tau * i / 20
            scale = rng.uniform(0.72, 1.15)
            points.append((
                int(cx + math.cos(a) * rx * scale),
                int(cy + math.sin(a) * ry * scale)
            ))
        d.polygon(points, fill=255)

    else:
        # Несколько отдельных полос.
        for _ in range(rng.randint(2, 4)):
            x = rng.randint(0, w)
            y = rng.randint(0, h)
            bw = rng.randint(max(8, w // 12), max(12, w // 3))
            bh = rng.randint(max(8, h // 12), max(12, h // 3))
            d.polygon(
                [(x, y), (x + bw, y + 4),
                 (x + bw - 8, y + bh), (x - 5, y + bh - 4)],
                fill=255
            )

    return mask


def draw_wood_overlay(w, h, rng, progress=0.5, is_anim=False, colors=None):
    w = max(1, int(w))
    h = max(1, int(h))

    # Композиция и вид коры сохраняются на протяжении ролика.
    base_seed = rng.randint(1, 2**30)
    composition_rng = random.Random(base_seed)

    palette = _palette(colors, composition_rng)
    style = composition_rng.randrange(len(WOOD_STYLES))

    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))

    # От одного до трёх независимых рваных фрагментов.
    count = composition_rng.randint(1, 3)

    objects = []
    for i in range(count):
        pw = int(w * composition_rng.uniform(0.32, 0.72))
        ph = int(h * composition_rng.uniform(0.20, 0.48))

        if count == 1:
            cx, cy = w // 2, h // 2
        else:
            cx = composition_rng.randint(0, w)
            cy = composition_rng.randint(0, h)

        objects.append((
            pw, ph, cx, cy,
            composition_rng.uniform(-45, 45),
            composition_rng.randrange(6),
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

        # Мягкая тень под рваной древесиной.
        shadow = Image.new("RGBA", (pw, ph), (20, 12, 7, 0))
        shadow.putalpha(mask.filter(ImageFilter.GaussianBlur(7)))

        shadow = shadow.rotate(
            rotation, expand=True,
            resample=Image.Resampling.BICUBIC
        )
        piece = piece.rotate(
            rotation, expand=True,
            resample=Image.Resampling.BICUBIC
        )

        # Небольшое движение только во время анимации.
        if is_anim:
            phase = p * math.tau + i * 1.7
            dx = int(math.sin(phase) * 3)
            dy = int(math.cos(phase) * 2)
        else:
            dx = dy = 0

        sx = int(cx - shadow.width // 2 + dx + 5)
        sy = int(cy - shadow.height // 2 + dy + 6)
        px = int(cx - piece.width // 2 + dx)
        py = int(cy - piece.height // 2 + dy)

        img.alpha_composite(shadow, (sx, sy))
        img.alpha_composite(piece, (px, py))

    return img
