
import math
import random

from PIL import Image, ImageDraw, ImageFilter


MOSAIC_STYLES = [
    "Квадратная плитка",
    "Стеклянная мозаика",
    "Шестиугольные соты",
    "Пазлы",
    "Рваные цветные фрагменты",
    "Крупная геометрическая мозаика",
]


def _palette(colors):
    result = []

    for color in colors or []:
        try:
            result.append(tuple(
                max(0, min(255, int(v)))
                for v in color[:3]
            ))
        except (TypeError, ValueError):
            pass

    if not result:
        result = [
            (239, 68, 68),
            (59, 130, 246),
            (16, 185, 129)
        ]

    while len(result) < 3:
        result.append(result[-1])

    return result[:3]


def _mix(a, b, t):
    return tuple(
        int(a[i] * (1 - t) + b[i] * t)
        for i in range(3)
    )


def _hex_points(cx, cy, radius, rotation=0):
    points = []

    for i in range(6):
        angle = math.radians(60 * i + 30 + rotation)

        points.append((
            int(cx + math.cos(angle) * radius),
            int(cy + math.sin(angle) * radius)
        ))

    return points


def _draw_tile(draw, x, y, size, color, rng):
    pad = max(2, size // 35)

    shadow = (12, 14, 18, 180)

    draw.rectangle(
        (x + pad + 4, y + pad + 5,
         x + size - pad + 4, y + size - pad + 5),
        fill=shadow
    )

    draw.rectangle(
        (x + pad, y + pad,
         x + size - pad, y + size - pad),
        fill=(*color, 245),
        outline=(25, 28, 34, 230),
        width=max(1, size // 55)
    )

    highlight = _mix(color, (255, 255, 255), 0.48)

    draw.line(
        (x + pad + 2, y + pad + 2,
         x + size - pad - 2, y + pad + 2),
        fill=(*highlight, 210),
        width=max(1, size // 45)
    )

    if rng.random() < 0.45:
        draw.line(
            (x + size // 3, y + pad + 4,
             x + size // 2, y + size - pad - 4),
            fill=(*highlight, 80),
            width=max(1, size // 70)
        )


def _draw_glass(draw, x, y, size, color, rng):
    points = [
        (x + rng.randint(0, size // 4), y),
        (x + size, y + rng.randint(0, size // 3)),
        (x + rng.randint(size // 2, size), y + size),
        (x, y + rng.randint(size // 2, size))
    ]

    draw.polygon(
        points,
        fill=(*color, 220),
        outline=(230, 240, 255, 210)
    )

    cx = sum(p[0] for p in points) // len(points)
    cy = sum(p[1] for p in points) // len(points)

    draw.line(
        (points[0], (cx, cy), points[2]),
        fill=(255, 255, 255, 160),
        width=max(1, size // 35)
    )

    draw.line(
        (points[1], (cx, cy), points[3]),
        fill=(20, 25, 35, 100),
        width=max(1, size // 45)
    )


def _draw_hex(draw, x, y, size, color, rng):
    radius = size // 2
    cx = x + radius
    cy = y + radius

    points = _hex_points(cx, cy, radius - 3)

    draw.polygon(
        [(px + 4, py + 5) for px, py in points],
        fill=(10, 12, 16, 150)
    )

    draw.polygon(
        points,
        fill=(*color, 245),
        outline=(25, 28, 34, 230)
    )

    highlight = _mix(color, (255, 255, 255), 0.55)

    draw.line(
        [points[0], points[1], points[2]],
        fill=(*highlight, 210),
        width=max(1, size // 35)
    )


def _draw_puzzle(draw, x, y, size, color, rng):
    pad = max(2, size // 30)
    tab = max(5, size // 5)

    draw.rectangle(
        (x + pad + 3, y + pad + 4,
         x + size - pad + 3, y + size - pad + 4),
        fill=(10, 12, 16, 150)
    )

    draw.rectangle(
        (x + pad, y + pad,
         x + size - pad, y + size - pad),
        fill=(*color, 245),
        outline=(25, 28, 34, 230),
        width=max(1, size // 50)
    )

    if rng.random() > 0.45:
        cx = x + size // 2

        draw.ellipse(
            (cx - tab // 2, y - tab // 2,
             cx + tab // 2, y + tab),
            fill=(*color, 245),
            outline=(25, 28, 34, 220),
            width=max(1, size // 55)
        )

    if rng.random() > 0.45:
        cy = y + size // 2

        draw.ellipse(
            (x + size - tab, cy - tab // 2,
             x + size + tab // 2, cy + tab // 2),
            fill=(*color, 245),
            outline=(25, 28, 34, 220),
            width=max(1, size // 55)
        )


def _draw_fragment(draw, x, y, size, color, rng):
    points = []

    for i in range(rng.randint(5, 8)):
        angle = math.tau * i / 7
        radius = size * rng.uniform(0.25, 0.65)

        points.append((
            int(x + size / 2 + math.cos(angle) * radius),
            int(y + size / 2 + math.sin(angle) * radius)
        ))

    draw.polygon(
        [(px + 4, py + 5) for px, py in points],
        fill=(8, 10, 14, 150)
    )

    draw.polygon(
        points,
        fill=(*color, 240),
        outline=(255, 255, 255, 180)
    )

    if len(points) >= 3:
        draw.line(
            (points[0], points[2]),
            fill=(255, 255, 255, 130),
            width=max(1, size // 40)
        )


def _draw_piece(draw, style, x, y, size, color, rng):
    if style == 0:
        _draw_tile(draw, x, y, size, color, rng)

    elif style == 1:
        _draw_glass(draw, x, y, size, color, rng)

    elif style == 2:
        _draw_hex(draw, x, y, size, color, rng)

    elif style == 3:
        _draw_puzzle(draw, x, y, size, color, rng)

    elif style == 4:
        _draw_fragment(draw, x, y, size, color, rng)

    else:
        _draw_tile(draw, x, y, size, color, rng)


def draw_mosaic_overlay(
    w,
    h,
    rng,
    colors,
    progress=0.5,
    is_anim=False
):
    w = max(1, int(w))
    h = max(1, int(h))

    palette = _palette(colors)

    # Случайные параметры выбираются один раз.
    # Seed анимации фиксирует форму и расположение фрагментов.
    seed = rng.randint(1, 2**30)
    base_rng = random.Random(seed)

    style = base_rng.randrange(len(MOSAIC_STYLES))
    full_background = base_rng.random() > 0.65

    size = base_rng.choice([
        max(36, min(w, h) // 20),
        max(58, min(w, h) // 13),
        max(85, min(w, h) // 9)
    ])

    # Случайная, но неизменная цветовая палитра композиции.
    use_palette = palette[:]
    base_rng.shuffle(use_palette)

    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")

    cells = []

    if style == 2:
        dx = int(size * 0.88)
        dy = int(size * 0.76)

        for row, y in enumerate(range(-dy, h + dy * 2, dy)):
            offset = dx // 2 if row % 2 else 0

            for x in range(-dx, w + dx * 2, dx):
                cells.append((x + offset, y))

    else:
        for y in range(-size, h + size, size):
            for x in range(-size, w + size, size):
                cells.append((x, y))

    base_rng.shuffle(cells)

    if full_background:
        selected = cells
    else:
        keep = max(
            4,
            int(len(cells) * base_rng.uniform(0.12, 0.32))
        )
        selected = cells[:keep]

    # Порядок и траектории движения сохраняются.
    p = max(0.0, min(1.0, float(progress)))

    if not is_anim:
        p = 1.0

    assemble = min(1.0, p * 1.25)

    for index, (tx, ty) in enumerate(selected):
        piece_rng = random.Random(seed + index * 7919)

        color = use_palette[index % len(use_palette)]

        # У каждой частицы своя начальная позиция.
        if is_anim:
            start_x = tx + int(
                math.cos(index * 2.17) * w * 0.35
            )
            start_y = ty + int(
                math.sin(index * 1.73) * h * 0.35
            )

            x = int(start_x * (1 - assemble) + tx * assemble)
            y = int(start_y * (1 - assemble) + ty * assemble)
        else:
            x, y = tx, ty

        # В прозрачном режиме фрагменты расположены
        # отдельными группами, а не закрывают весь экран.
        _draw_piece(
            draw,
            style,
            x,
            y,
            size,
            color,
            piece_rng
        )

    return img
