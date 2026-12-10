
import random
from PIL import Image, ImageDraw, ImageFilter


def _clamp(color):
    try:
        return tuple(max(0, min(255, int(v))) for v in color[:3])
    except Exception:
        return (220, 220, 220)


def _mix(a, b, t):
    return tuple(
        int(a[i] * (1 - t) + b[i] * t)
        for i in range(3)
    )


def _light(color, amount):
    return tuple(min(255, v + amount) for v in color)


def _dark(color, amount):
    return tuple(max(0, v - amount) for v in color)


def _make_tape(length, width, style, color, rng):
    pad = max(12, width // 2)

    im = Image.new(
        "RGBA",
        (length + pad * 2, width + pad * 2),
        (0, 0, 0, 0)
    )

    d = ImageDraw.Draw(im, "RGBA")

    x0, y0 = pad, pad
    x1, y1 = x0 + length, y0 + width

    color = _clamp(color)
    light = _light(color, 48)
    dark = _dark(color, 48)

    if style == 0:
        # Прозрачный упаковочный скотч с оттенком палитры.
        fill = (*_mix(color, (220, 235, 240), 0.62), 105)
        edge = (*light, 185)
        opacity = 105
        paper = False

    elif style == 1:
        # Старая пожелтевшая лента.
        fill = (*_mix(color, (205, 178, 125), 0.62), 225)
        edge = (*_mix(light, (245, 220, 175), 0.55), 250)
        opacity = 225
        paper = True

    elif style == 2:
        # Цветная виниловая изолента.
        fill = (*color, 240)
        edge = (*light, 255)
        opacity = 240
        paper = False

    elif style == 3:
        # Малярная лента с бумажной фактурой.
        fill = (*_mix(color, (205, 195, 165), 0.58), 230)
        edge = (*_mix(light, (245, 235, 205), 0.5), 250)
        opacity = 230
        paper = True

    else:
        # Полупрозрачная техническая плёнка.
        fill = (*_mix(color, (235, 240, 245), 0.18), 145)
        edge = (*light, 210)
        opacity = 145
        paper = False

    # Неровные рваные боковые края.
    step = max(3, width // 8)
    left = []
    right = []

    for pos in range(0, width + step, step):
        left.append((
            x0 + rng.randint(-3, 3),
            y0 + pos
        ))
        right.append((
            x1 + rng.randint(-3, 3),
            y0 + pos
        ))

    polygon = left + list(reversed(right))

    d.polygon(
        polygon,
        fill=fill,
        outline=edge
    )

    # Затемнённая нижняя кромка.
    d.line(
        (x0, y1 - 1, x1, y1 - 1),
        fill=(*dark, min(190, opacity)),
        width=max(1, width // 18)
    )

    # Светлая верхняя кромка.
    d.line(
        (x0 + 2, y0 + 1, x1 - 2, y0 + 1),
        fill=edge,
        width=max(1, width // 24)
    )

    # Продольные складки, заломы и блики.
    for _ in range(rng.randint(4, 10)):
        px = rng.randint(x0 + 2, max(x0 + 2, x1 - 2))
        py = rng.randint(y0 + 2, max(y0 + 2, y1 - 2))

        d.line(
            (
                px,
                py,
                px + rng.randint(3, max(4, width)),
                py + rng.randint(-3, 3)
            ),
            fill=(255, 255, 255, rng.randint(25, 115)),
            width=1
        )

    # Микроцарапины и волокна.
    for _ in range(rng.randint(10, 24)):
        px = rng.randint(x0 + 2, max(x0 + 2, x1 - 2))
        py = rng.randint(y0 + 2, max(y0 + 2, y1 - 2))

        if paper:
            line_color = (*_dark(color, 65), rng.randint(30, 105))
        else:
            line_color = (255, 255, 255, rng.randint(20, 85))

        d.line(
            (
                px,
                py,
                px + rng.randint(2, 12),
                py + rng.randint(-2, 2)
            ),
            fill=line_color,
            width=1
        )

    # Блики на прозрачной и виниловой плёнке.
    if not paper:
        d.line(
            (
                x0 + width // 2,
                y0 + width // 4,
                x1 - width // 2,
                y0 + width // 4
            ),
            fill=(255, 255, 255, 105),
            width=max(1, width // 10)
        )

        if style in (0, 4):
            d.line(
                (
                    x0 + width,
                    y0 + width * 3 // 4,
                    x1 - width,
                    y0 + width * 3 // 4
                ),
                fill=(255, 255, 255, 55),
                width=1
            )

    # Бумажные волокна.
    if paper:
        for _ in range(max(8, width // 2)):
            px = rng.randint(x0 + 2, max(x0 + 2, x1 - 2))
            py = rng.randint(y0 + 2, max(y0 + 2, y1 - 2))

            d.line(
                (px, py, px + rng.randint(2, 9), py),
                fill=(*_dark(color, 65), rng.randint(25, 95)),
                width=1
            )

    # Отогнутый угол.
    if rng.random() < 0.6:
        side = rng.choice([x0, x1])

        fold = [
            (side, y0),
            (
                side + rng.randint(-10, 10),
                y0 + rng.randint(5, 13)
            ),
            (
                side,
                y0 + rng.randint(12, max(13, width // 2))
            )
        ]

        d.polygon(
            fold,
            fill=(*light, 195)
        )

        d.line(
            fold[:2],
            fill=(255, 255, 255, 190),
            width=1
        )

    # Отверстия и мелкие дефекты.
    if rng.random() < 0.25:
        px = rng.randint(x0 + 5, max(x0 + 5, x1 - 5))
        py = rng.randint(y0 + 3, max(y0 + 3, y1 - 3))
        rr = max(1, width // 18)

        d.ellipse(
            (px - rr, py - rr, px + rr, py + rr),
            fill=(25, 22, 18, 85)
        )

    return im


def _place(canvas, strip, cx, cy, angle):
    rotated = strip.rotate(
        angle,
        expand=True,
        resample=Image.Resampling.BICUBIC
    )

    x = int(cx - rotated.width / 2)
    y = int(cy - rotated.height / 2)

    # Мягкая тень.
    alpha = rotated.getchannel("A")

    shadow = Image.new(
        "RGBA",
        rotated.size,
        (0, 0, 0, 0)
    )

    shadow.putalpha(
        alpha.point(lambda a: int(a * 0.38))
    )

    shadow = shadow.filter(
        ImageFilter.GaussianBlur(
            max(2, strip.width // 12)
        )
    )

    canvas.alpha_composite(
        shadow,
        (x + 3, y + 5)
    )

    canvas.alpha_composite(
        rotated,
        (x, y)
    )


def draw_tape_overlay(
    w,
    h,
    rng,
    colors,
    progress=0.5,
    is_anim=False
):
    w = max(1, int(w))
    h = max(1, int(h))

    img = Image.new(
        "RGBA",
        (w, h),
        (0, 0, 0, 0)
    )

    if not colors:
        colors = [(225, 215, 190)]

    palette = [_clamp(c) for c in colors]

    p = max(0.0, min(1.0, float(progress)))

    count = rng.randint(2, 7)

    min_dim = min(w, h)
    max_dim = max(w, h)

    for i in range(count):
        # Последовательное появление полос.
        if is_anim:
            visibility = p * count - i

            if visibility <= 0:
                continue

            reveal = min(1.0, visibility)
        else:
            reveal = 1.0

        style = rng.randint(0, 4)
        color = rng.choice(palette)

        width = rng.randint(
            max(14, min_dim // 65),
            max(24, min_dim // 25)
        )

        full_length = rng.randint(
            max(45, int(min_dim * 0.22)),
            max(60, int(max_dim * 0.75))
        )

        current_length = max(
            25,
            int(full_length * reveal)
        )

        strip = _make_tape(
            current_length,
            width,
            style,
            color,
            rng
        )

        angle = rng.choice([
            0,
            0,
            90,
            -90,
            45,
            -45,
            rng.uniform(-35, 35)
        ])

        cx = rng.randint(
            int(w * 0.12),
            max(int(w * 0.12), int(w * 0.88))
        )

        cy = rng.randint(
            int(h * 0.10),
            max(int(h * 0.10), int(h * 0.90))
        )

        _place(
            img,
            strip,
            cx,
            cy,
            angle
        )

    return img
