
import math
import random

from PIL import Image, ImageDraw, ImageFilter


GRID_STYLES = [
    "Проволочная сетка",
    "Перфорированный металл",
    "Сотовая решётка",
    "Квадратные ячейки",
    "Вентиляционные прорези",
    "Промышленные секции",
    "Радиальная решётка",
    "Двойная 3D-сетка",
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
            (130, 145, 155),
            (65, 80, 95),
            (205, 210, 215)
        ]

    while len(result) < 3:
        result.append(result[-1])

    return result[:3]


def _mix(a, b, amount):
    return tuple(
        int(a[i] * (1 - amount) + b[i] * amount)
        for i in range(3)
    )


def _line(draw, points, color, width):
    draw.line(
        points,
        fill=(*color[:3], color[3]),
        width=max(1, int(width)),
        joint="curve"
    )


def _draw_wire(draw, w, h, step, ox, oy, base, light):
    width = max(2, step // 16)

    for x in range(-step, w + step * 2, step):
        xx = x + ox % step

        _line(
            draw,
            [(xx, 0), (xx, h)],
            (*base, 245),
            width
        )

        _line(
            draw,
            [(xx - 1, 0), (xx - 1, h)],
            (*light, 170),
            max(1, width // 3)
        )

    for y in range(-step, h + step * 2, step):
        yy = y + oy % step

        _line(
            draw,
            [(0, yy), (w, yy)],
            (*base, 245),
            width
        )

        _line(
            draw,
            [(0, yy - 1), (w, yy - 1)],
            (*light, 170),
            max(1, width // 3)
        )


def _draw_perforation(sheet, mask, w, h, step, ox, oy, base, light, rng):
    md = ImageDraw.Draw(mask)
    sd = ImageDraw.Draw(sheet, "RGBA")

    radius = max(3, int(step * 0.34))
    stagger = rng.random() > 0.45

    for row, y in enumerate(range(-step, h + step * 2, step)):
        shift = step // 2 if stagger and row % 2 else 0

        for x in range(-step, w + step * 2, step):
            xx = x + shift + ox % step
            yy = y + oy % step

            md.ellipse(
                (xx - radius, yy - radius,
                 xx + radius, yy + radius),
                fill=0
            )

            sd.arc(
                (xx - radius - 3, yy - radius - 3,
                 xx + radius + 3, yy + radius + 3),
                35, 215,
                fill=(*light, 220),
                width=max(2, step // 35)
            )

            sd.arc(
                (xx - radius, yy - radius,
                 xx + radius, yy + radius),
                215, 350,
                fill=(*base, 180),
                width=max(2, step // 40)
            )


def _draw_honeycomb(sheet, mask, w, h, step, ox, oy, base, light):
    md = ImageDraw.Draw(mask)
    sd = ImageDraw.Draw(sheet, "RGBA")

    radius = step * 0.37
    row_step = int(step * 0.86)

    for row, y in enumerate(range(-step, h + step * 2, row_step)):
        shift = step // 2 if row % 2 else 0

        for x in range(-step, w + step * 2, step):
            xx = x + shift + ox % step
            yy = y + oy % row_step

            points = []

            for i in range(6):
                angle = math.radians(60 * i - 30)
                points.append((
                    int(xx + math.cos(angle) * radius),
                    int(yy + math.sin(angle) * radius)
                ))

            md.polygon(points, fill=0)

            sd.line(
                points + [points[0]],
                fill=(*light, 230),
                width=max(2, step // 28),
                joint="curve"
            )


def _draw_square_cells(sheet, mask, w, h, step, ox, oy, base, light, rng):
    md = ImageDraw.Draw(mask)
    sd = ImageDraw.Draw(sheet, "RGBA")

    pad = max(5, step // 6)
    radius = max(4, step // 12)

    for y in range(-step, h + step * 2, step):
        for x in range(-step, w + step * 2, step):
            xx = x + ox % step
            yy = y + oy % step

            box = (
                xx + pad,
                yy + pad,
                xx + step - pad,
                yy + step - pad
            )

            md.rounded_rectangle(
                box,
                radius=radius,
                fill=0
            )

            sd.rounded_rectangle(
                (
                    box[0] - 3,
                    box[1] - 3,
                    box[2] + 3,
                    box[3] + 3
                ),
                radius=radius,
                outline=(*light, 225),
                width=max(2, step // 30)
            )

            sd.line(
                (box[0], box[1], box[2], box[1]),
                fill=(*base, 220),
                width=max(2, step // 25)
            )


def _draw_vents(sheet, mask, w, h, step, ox, oy, base, light, rng):
    md = ImageDraw.Draw(mask)
    sd = ImageDraw.Draw(sheet, "RGBA")

    vertical = rng.random() > 0.35

    if vertical:
        cell_w = max(25, step // 2)
        cell_h = max(65, step * 2)
    else:
        cell_w = max(65, step * 2)
        cell_h = max(25, step // 2)

    slot_w = max(7, int(cell_w * 0.35))
    slot_h = max(7, int(cell_h * 0.68))

    for y in range(-cell_h, h + cell_h * 2, cell_h):
        for x in range(-cell_w, w + cell_w * 2, cell_w):
            xx = x + ox % cell_w
            yy = y + oy % cell_h

            box = (
                xx + (cell_w - slot_w) // 2,
                yy + (cell_h - slot_h) // 2,
                xx + (cell_w + slot_w) // 2,
                yy + (cell_h + slot_h) // 2
            )

            md.rounded_rectangle(
                box,
                radius=min(slot_w, slot_h) // 2,
                fill=0
            )

            sd.rounded_rectangle(
                (
                    box[0] - 3,
                    box[1] - 3,
                    box[2] + 3,
                    box[3] + 3
                ),
                radius=min(slot_w, slot_h) // 2,
                outline=(*light, 210),
                width=2
            )


def _draw_industrial(sheet, mask, w, h, step, ox, oy, base, light):
    md = ImageDraw.Draw(mask)
    sd = ImageDraw.Draw(sheet, "RGBA")

    row_h = max(65, step)

    for row, y in enumerate(range(-row_h, h + row_h * 2, row_h)):
        yy = y + oy % row_h

        if row % 2 == 0:
            sq = max(12, row_h // 3)

            for x in range(10, w + sq * 2, sq * 2):
                xx = x + ox % (sq * 2)

                md.rectangle(
                    (
                        xx,
                        yy + row_h // 2 - sq // 2,
                        xx + sq,
                        yy + row_h // 2 + sq // 2
                    ),
                    fill=0
                )

        else:
            sd.rectangle(
                (0, yy + 5, w, yy + row_h - 5),
                outline=(*base, 230),
                width=max(2, row_h // 25)
            )

            _line(
                sd,
                [(0, yy + row_h // 2),
                 (w, yy + row_h // 2)],
                (*light, 210),
                max(2, row_h // 30)
            )


def _draw_radial(sheet, mask, w, h, step, ox, oy, base, light):
    md = ImageDraw.Draw(mask)
    sd = ImageDraw.Draw(sheet, "RGBA")

    cx = w // 2 + ox
    cy = h // 2 + oy
    max_radius = int(math.hypot(w, h) * 0.65)

    ring_step = max(35, step // 2)

    for radius in range(ring_step, max_radius, ring_step):
        md.ellipse(
            (
                cx - radius,
                cy - radius,
                cx + radius,
                cy + radius
            ),
            outline=0,
            width=max(5, ring_step // 2)
        )

        sd.ellipse(
            (
                cx - radius,
                cy - radius,
                cx + radius,
                cy + radius
            ),
            outline=(*light, 200),
            width=max(2, ring_step // 14)
        )

    for angle in range(0, 360, 20):
        rad = math.radians(angle)

        endpoint = (
            int(cx + math.cos(rad) * max_radius),
            int(cy + math.sin(rad) * max_radius)
        )

        _line(
            sd,
            [(cx, cy), endpoint],
            (*base, 230),
            max(5, ring_step // 3)
        )


def _draw_double_grid(sheet, mask, w, h, step, ox, oy, base, light):
    md = ImageDraw.Draw(mask)
    sd = ImageDraw.Draw(sheet, "RGBA")

    pad = max(5, int(step * 0.18))

    for y in range(-step, h + step * 2, step):
        for x in range(-step, w + step * 2, step):
            xx = x + ox % step
            yy = y + oy % step

            md.rectangle(
                (
                    xx + pad,
                    yy + pad,
                    xx + step - pad,
                    yy + step - pad
                ),
                fill=0
            )

    offset = step // 3
    lw = max(3, step // 12)

    for x in range(-step, w + step * 2, step):
        xx = x + offset + ox % step

        _line(
            sd,
            [(xx, 0), (xx, h)],
            (*base, 220),
            lw
        )

    for y in range(-step, h + step * 2, step):
        yy = y + offset + oy % step

        _line(
            sd,
            [(0, yy), (w, yy)],
            (*base, 220),
            lw
        )

    for x in range(-step, w + step * 2, step):
        xx = x + ox % step

        _line(
            sd,
            [(xx, 0), (xx, h)],
            (*light, 170),
            max(1, lw // 3)
        )


def _add_wear(img, rng, amount=0.0015):
    draw = ImageDraw.Draw(img, "RGBA")
    w, h = img.size

    count = max(20, int(w * h * amount))

    for _ in range(count):
        x = rng.randrange(w)
        y = rng.randrange(h)

        alpha = rng.randint(25, 100)

        if rng.random() < 0.5:
            draw.point(
                (x, y),
                fill=(255, 255, 255, alpha)
            )
        else:
            draw.point(
                (x, y),
                fill=(0, 0, 0, alpha)
            )

    return img


def draw_grid_overlay(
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

    # Выбор стиля и геометрии фиксируется для композиции.
    style = rng.randrange(len(GRID_STYLES))
    seed = rng.randint(1, 2**30)
    base_rng = random.Random(seed)

    col = base_rng.choice(palette)
    dark = _mix(col, (10, 13, 18), 0.65)
    light = _mix(col, (255, 255, 255), 0.58)

    small = min(w, h)

    step_options = [
        max(25, small // 22),
        max(42, small // 14),
        max(65, small // 9)
    ]

    step = base_rng.choice(step_options)

    # Небольшой параллакс без смены типа решётки.
    p = max(0.0, min(1.0, float(progress)))

    if is_anim:
        ox = int(math.sin(p * math.tau) * step * 0.16)
        oy = int(math.cos(p * math.tau) * step * 0.16)
    else:
        ox = base_rng.randint(0, step - 1)
        oy = base_rng.randint(0, step - 1)

    if style == 0:
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img, "RGBA")

        _draw_wire(
            draw, w, h, step,
            ox, oy, col, light
        )

        return _add_wear(img, base_rng)

    # Лист с вырезанными прозрачными ячейками.
    sheet = Image.new(
        "RGBA",
        (w, h),
        (*col, 245)
    )

    mask = Image.new("L", (w, h), 255)

    if style == 1:
        _draw_perforation(
            sheet, mask, w, h,
            step, ox, oy, dark, light, base_rng
        )

    elif style == 2:
        _draw_honeycomb(
            sheet, mask, w, h,
            step, ox, oy, dark, light
        )

    elif style == 3:
        _draw_square_cells(
            sheet, mask, w, h,
            step, ox, oy, dark, light, base_rng
        )

    elif style == 4:
        _draw_vents(
            sheet, mask, w, h,
            step, ox, oy, dark, light, base_rng
        )

    elif style == 5:
        _draw_industrial(
            sheet, mask, w, h,
            step, ox, oy, dark, light
        )

    elif style == 6:
        _draw_radial(
            sheet, mask, w, h,
            step, ox, oy, dark, light
        )

    else:
        _draw_double_grid(
            sheet, mask, w, h,
            step, ox, oy, dark, light
        )

    # Сохраняем прозрачность отверстий.
    sheet.putalpha(mask)

    # Лёгкий металлический износ.
    sheet = _add_wear(sheet, base_rng, 0.0008)

    return sheet
