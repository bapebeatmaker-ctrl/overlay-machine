
import math
import random
from PIL import Image, ImageDraw, ImageFilter


def _clamp_color(color):
    try:
        return tuple(
            max(0, min(255, int(v)))
            for v in color[:3]
        )
    except Exception:
        return (220, 220, 220)


def _lighten(color, amount=35):
    return tuple(
        min(255, c + amount)
        for c in color
    )


def _darken(color, amount=55):
    return tuple(
        max(0, c - amount)
        for c in color
    )


def _rough_edge(length, width, rng, amplitude):
    points = []
    step = max(4, width // 7)

    for y in range(0, width + step, step):
        points.append((
            rng.randint(-amplitude, amplitude),
            min(width, y)
        ))

    return points


def _make_tape_strip(length, width, style, color, rng):
    margin = max(12, width // 3)

    im = Image.new(
        "RGBA",
        (length + margin * 2, width + margin * 2),
        (0, 0, 0, 0)
    )

    d = ImageDraw.Draw(im, "RGBA")

    x0 = margin
    y0 = margin
    x1 = x0 + length
    y1 = y0 + width

    color = _clamp_color(color)

    if style == 0:
        # Прозрачный скотч
        fill = (225, 238, 245, 105)
        edge = (255, 255, 255, 190)
        gloss = True

    elif style == 1:
        # Старая бумажная клейкая лента
        fill = (220, 205, 166, 225)
        edge = (250, 231, 190, 245)
        gloss = False

    elif style == 2:
        # Цветная виниловая лента
        fill = (*color, 235)
        edge = (*_lighten(color, 45), 255)
        gloss = True

    elif style == 3:
        # Малярная лента
        fill = (190, 181, 155, 225)
        edge = (235, 226, 200, 245)
        gloss = False

    else:
        # Полупрозрачная техническая лента
        fill = (*color, 150)
        edge = (*_lighten(color, 60), 220)
        gloss = True

    # Неровные рваные края на концах ленты.
    left = [
        (x0 + rng.randint(-5, 5), y0 + y)
        for _, y in _rough_edge(length, width, rng, 5)
    ]

    right = [
        (x1 + rng.randint(-5, 5), y0 + y)
        for _, y in _rough_edge(length, width, rng, 5)
    ]

    polygon = left + list(reversed(right))

    d.polygon(
        polygon,
        fill=fill,
        outline=edge
    )

    # Тонкие продольные края.
    d.line(
        (x0 + 4, y0 + 2, x1 - 4, y0 + 2),
        fill=edge,
        width=max(1, width // 35)
    )

    d.line(
        (x0 + 4, y1 - 2, x1 - 4, y1 - 2),
        fill=(*_darken(color, 15), 100),
        width=max(1, width // 35)
    )

    if gloss:
        d.line(
            (x0 + 8, y0 + width * 0.25,
             x1 - 8, y0 + width * 0.25),
            fill=(255, 255, 255, 125),
            width=max(1, width // 12)
        )

        # Световые блики.
        for _ in range(rng.randint(2, 5)):
            px = rng.randint(x0 + 5, max(x0 + 5, x1 - 5))
            py = rng.randint(y0 + 4, max(y0 + 4, y1 - 4))

            d.line(
                (px, py, px + rng.randint(4, 18), py),
                fill=(255, 255, 255, 90),
                width=2
            )

    # Волокна, складки и небольшие заломы.
    for _ in range(rng.randint(3, 9)):
        px = rng.randint(x0 + 3, max(x0 + 3, x1 - 3))
        py = rng.randint(y0 + 3, max(y0 + 3, y1 - 3))

        d.line(
            (
                px,
                py,
                px + rng.randint(-8, 8),
                py + rng.randint(-3, 3)
            ),
            fill=(255, 255, 255, rng.randint(35, 100)),
            width=1
        )

    # Иногда оторванный уголок.
    if rng.random() < 0.45:
        side = rng.choice([x0, x1])
        corner = [
            (side, y0),
            (side + rng.randint(-12, 12), y0 + rng.randint(4, 12)),
            (side, y0 + rng.randint(12, width // 2 + 1))
        ]

        d.polygon(
            corner,
            fill=(*_lighten(color, 45), 160)
        )

    return im


def _place_strip(canvas, strip, cx, cy, angle):
    rotated = strip.rotate(
        angle,
        expand=True,
        resample=Image.Resampling.BICUBIC
    )

    x = int(cx - rotated.width / 2)
    y = int(cy - rotated.height / 2)

    canvas.alpha_composite(
        rotated,
        (x, y)
    )


def draw_tape_overlay(w, h, rng, colors,
                      progress=0.5, is_anim=False):

    img = Image.new(
        "RGBA",
        (w, h),
        (0, 0, 0, 0)
    )

    if w < 1 or h < 1:
        return img

    if not colors:
        colors = [(230, 220, 190)]

    p = max(0.0, min(1.0, float(progress))) if is_anim else 1.0

    # Количество фрагментов фиксируется начальным seed.
    count = rng.randint(2, 6)

    min_dim = min(w, h)
    max_dim = max(w, h)

    for i in range(count):

        # Постепенное появление полос.
        if is_anim:
            visibility = p * count - i

            if visibility <= 0:
                continue

            reveal = min(1.0, visibility)
        else:
            reveal = 1.0

        style = rng.randint(0, 4)
        color = _clamp_color(rng.choice(colors))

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

        strip = _make_tape_strip(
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

        # Распределение по всей площади,
        # но без обязательной рамки по краям.
        cx = rng.randint(
            int(w * 0.12),
            max(int(w * 0.12), int(w * 0.88))
        )

        cy = rng.randint(
            int(h * 0.10),
            max(int(h * 0.10), int(h * 0.90))
        )

        _place_strip(
            img,
            strip,
            cx,
            cy,
            angle
        )

    return img
