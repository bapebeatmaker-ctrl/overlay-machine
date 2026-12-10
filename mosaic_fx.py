
import math
import random

from PIL import (
    Image,
    ImageDraw,
    ImageFilter,
    ImageChops,
)


MOSAIC_STYLES = [
    "Керамическая плитка",
    "Стеклянная мозаика",
    "Шестиугольная мозаика",
    "Каменные фрагменты",
    "Мозаика-пазл",
    "Геометрические осколки",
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
            (210, 75, 55),
            (55, 135, 185),
            (210, 175, 85),
        ]

    while len(result) < 3:
        result.append(result[-1])

    return result[:3]


def _mix(a, b, amount):
    return tuple(
        max(0, min(255, int(
            a[i] * (1 - amount) + b[i] * amount
        )))
        for i in range(3)
    )


def _shade(color, factor):
    return tuple(
        max(0, min(255, int(v * factor)))
        for v in color
    )


def _make_polygon_mask(size, points):
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).polygon(points, fill=255)
    return mask


def _make_puzzle_mask(size, rng):
    width, height = size
    mask = Image.new("L", size, 0)
    draw = ImageDraw.Draw(mask)

    # Основная форма детали.
    margin = max(3, min(width, height) // 12)

    x0 = margin
    y0 = margin
    x1 = width - margin
    y1 = height - margin

    draw.rectangle(
        (x0, y0, x1, y1),
        fill=255
    )

    tab = max(5, min(width, height) // 5)

    # У каждой стороны случайно появляется
    # выступ, выемка или ровный край.
    sides = [
        "top",
        "right",
        "bottom",
        "left",
    ]

    rng.shuffle(sides)

    for side in sides:
        mode = rng.choice([
            "tab",
            "hole",
            "flat",
        ])

        if mode == "flat":
            continue

        if side in ("top", "bottom"):
            cx = rng.randint(
                x0 + tab,
                max(x0 + tab, x1 - tab)
            )
            cy = y0 if side == "top" else y1

        else:
            cx = x1 if side == "right" else x0
            cy = rng.randint(
                y0 + tab,
                max(y0 + tab, y1 - tab)
            )

        box = (
            cx - tab // 2,
            cy - tab // 2,
            cx + tab // 2,
            cy + tab // 2,
        )

        if mode == "tab":
            draw.ellipse(box, fill=255)

        elif mode == "hole":
            draw.ellipse(box, fill=0)

    return mask


def _make_hex_mask(size, rng):
    width, height = size
    radius = min(width, height) * 0.46

    cx = width / 2
    cy = height / 2

    points = []

    rotation = rng.uniform(-12, 12)

    for i in range(6):
        angle = math.radians(i * 60 + 30 + rotation)
        r = radius * rng.uniform(0.94, 1.04)

        points.append((
            int(cx + math.cos(angle) * r),
            int(cy + math.sin(angle) * r),
        ))

    return _make_polygon_mask(size, points)


def _make_shard_mask(size, rng):
    width, height = size

    cx = width / 2
    cy = height / 2

    count = rng.randint(4, 8)
    rotation = rng.random() * math.tau

    points = []

    for i in range(count):
        angle = rotation + math.tau * i / count
        radius = rng.uniform(0.55, 0.98)

        points.append((
            int(cx + math.cos(angle) * width * 0.46 * radius),
            int(cy + math.sin(angle) * height * 0.46 * radius),
        ))

    return _make_polygon_mask(size, points)


def _make_tile_mask(size, rng, kind):
    if kind == "puzzle":
        return _make_puzzle_mask(size, rng)

    if kind == "hex":
        return _make_hex_mask(size, rng)

    if kind == "shard":
        return _make_shard_mask(size, rng)

    width, height = size
    mask = Image.new("L", size, 0)
    draw = ImageDraw.Draw(mask)

    margin = max(2, min(width, height) // 18)

    if kind == "glass":
        points = []

        for i in range(5):
            angle = math.tau * i / 5 + rng.uniform(-0.2, 0.2)
            radius = rng.uniform(0.36, 0.49)

            points.append((
                int(width / 2 + math.cos(angle) * width * radius),
                int(height / 2 + math.sin(angle) * height * radius),
            ))

        draw.polygon(points, fill=255)

    elif kind == "stone":
        points = []

        for i in range(rng.randint(6, 9)):
            angle = math.tau * i / 8
            radius = rng.uniform(0.37, 0.49)

            points.append((
                int(width / 2 + math.cos(angle) * width * radius),
                int(height / 2 + math.sin(angle) * height * radius),
            ))

        draw.polygon(points, fill=255)

    else:
        # Плитка с неровными краями.
        x0 = margin
        y0 = margin
        x1 = width - margin
        y1 = height - margin

        points = [
            (x0 + rng.randint(0, margin), y0),
            (x1 - rng.randint(0, margin), y0 + rng.randint(-2, 2)),
            (x1, y0 + rng.randint(0, margin)),
            (x1 + rng.randint(-2, 2), y1 - rng.randint(0, margin)),
            (x1 - rng.randint(0, margin), y1),
            (x0 + rng.randint(0, margin), y1 + rng.randint(-2, 2)),
            (x0, y1 - rng.randint(0, margin)),
            (x0 + rng.randint(-2, 2), y0 + rng.randint(0, margin)),
        ]

        draw.polygon(points, fill=255)

    return mask


def _make_surface(size, color, rng, kind):
    width, height = size

    base = _shade(color, rng.uniform(0.83, 1.12))
    light = _mix(base, (255, 255, 255), 0.42)
    dark = _shade(base, 0.42)

    surface = Image.new(
        "RGBA",
        size,
        (*base, 255)
    )

    draw = ImageDraw.Draw(surface, "RGBA")

    # Неоднородная фактура материала.
    for _ in range(max(12, width * height // 420)):
        x = rng.randrange(width)
        y = rng.randrange(height)

        radius = rng.choice([1, 1, 2, 3])
        shade = light if rng.random() > 0.5 else dark

        draw.ellipse(
            (
                x - radius,
                y - radius,
                x + radius,
                y + radius,
            ),
            fill=(*shade, rng.randint(15, 75))
        )

    # Прожилки и царапины.
    for _ in range(rng.randint(2, 7)):
        x = rng.randint(0, width - 1)
        y = rng.randint(0, height - 1)

        draw.line(
            (
                x,
                y,
                x + rng.randint(-width // 3, width // 3),
                y + rng.randint(-height // 3, height // 3),
            ),
            fill=(*light, rng.randint(30, 110)),
            width=rng.choice([1, 1, 2])
        )

    if kind in ("glass", "glossy"):
        # Стеклянные отражения.
        draw.line(
            (
                width * 0.2,
                height * 0.18,
                width * 0.75,
                height * 0.72,
            ),
            fill=(255, 255, 255, 155),
            width=max(2, width // 18)
        )

        draw.line(
            (
                width * 0.28,
                height * 0.12,
                width * 0.82,
                height * 0.65,
            ),
            fill=(255, 255, 255, 75),
            width=max(1, width // 35)
        )

    if kind in ("stone", "shard"):
        # Минеральные точки и трещины.
        for _ in range(rng.randint(5, 14)):
            x = rng.randint(0, width - 1)
            y = rng.randint(0, height - 1)

            draw.ellipse(
                (x, y, x + 2, y + 2),
                fill=(*dark, rng.randint(40, 130))
            )

    if kind == "puzzle":
        # Плотная поверхность пазла.
        draw.line(
            (
                width * 0.15,
                height * 0.25,
                width * 0.8,
                height * 0.25,
            ),
            fill=(*light, 90),
            width=1
        )

    return surface


def _make_outline(mask, color, width=3):
    expanded = mask.filter(
        ImageFilter.MaxFilter(width * 2 + 1)
    )

    outline = ImageChops.subtract(expanded, mask)

    layer = Image.new(
        "RGBA",
        mask.size,
        (*color, 0)
    )

    layer.putalpha(outline)

    return layer


def _render_piece(
    canvas,
    x,
    y,
    size,
    kind,
    color,
    outline_only,
    rng
):
    width, height = size

    if width < 8 or height < 8:
        return

    local_rng = rng

    mask = _make_tile_mask(
        size,
        local_rng,
        kind
    )

    if mask.getbbox() is None:
        return

    # Тень под отдельной деталью.
    shadow_mask = Image.new("L", size, 0)
    shadow_mask.paste(mask, (4, 6))

    shadow_mask = shadow_mask.filter(
        ImageFilter.GaussianBlur(5)
    )

    shadow = Image.new(
        "RGBA",
        size,
        (0, 0, 0, 0)
    )
    shadow.putalpha(shadow_mask.point(
        lambda value: int(value * 0.55)
    ))

    canvas.alpha_composite(
        shadow,
        (int(x), int(y))
    )

    dark = _shade(color, 0.36)
    light = _mix(color, (255, 255, 255), 0.65)

    if outline_only:
        # Контурная деталь без цветной заливки.
        line_width = max(2, min(width, height) // 22)

        outline = _make_outline(
            mask,
            light,
            line_width
        )

        canvas.alpha_composite(
            outline,
            (int(x), int(y))
        )

        # Внутренний тонкий контур.
        inner = mask.filter(
            ImageFilter.MinFilter(3)
        )

        inner_outline = ImageChops.subtract(
            mask,
            inner
        )

        inner_layer = Image.new(
            "RGBA",
            size,
            (*dark, 0)
        )
        inner_layer.putalpha(
            inner_outline.point(lambda v: int(v * 0.8))
        )

        canvas.alpha_composite(
            inner_layer,
            (int(x), int(y))
        )

    else:
        surface_kind = kind

        if kind == "tile":
            surface_kind = "stone"

        if kind == "puzzle":
            surface_kind = "puzzle"

        if kind == "glass":
            surface_kind = "glass"

        surface = _make_surface(
            size,
            color,
            local_rng,
            surface_kind
        )

        surface.putalpha(mask)

        canvas.alpha_composite(
            surface,
            (int(x), int(y))
        )

        # Объёмный внешний край.
        edge = _make_outline(
            mask,
            dark,
            max(2, min(width, height) // 24)
        )

        canvas.alpha_composite(
            edge,
            (int(x), int(y))
        )

        # Световой кант.
        highlight_mask = mask.filter(
            ImageFilter.MinFilter(3)
        )

        highlight_edge = ImageChops.subtract(
            mask,
            highlight_mask
        )

        highlight_layer = Image.new(
            "RGBA",
            size,
            (*light, 0)
        )
        highlight_layer.putalpha(
            highlight_edge.point(lambda v: int(v * 0.75))
        )

        canvas.alpha_composite(
            highlight_layer,
            (int(x), int(y))
        )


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

    # Один seed на всю композицию.
    # Благодаря этому ANIMATE не меняет выбранные детали.
    seed = rng.randint(1, 2**30)
    base_rng = random.Random(seed)

    canvas = Image.new(
        "RGBA",
        (w, h),
        (0, 0, 0, 0)
    )

    # Тип композиции.
    composition = base_rng.choice([
        "смешанная",
        "мозаика",
        "пазлы",
        "осколки",
        "геометрия",
        "смешанная",
    ])

    # Случайный масштаб элементов.
    scale = base_rng.choice([0.65, 0.85, 1.0, 1.25])

    base_size = max(
        25,
        int(min(w, h) / base_rng.choice([17, 14, 11]) * scale)
    )

    count = base_rng.randint(8, 24)

    # Разные схемы расположения.
    layout = base_rng.choice([
        "скопление",
        "диагональ",
        "разброс",
        "угол",
        "полоса",
    ])

    center_x = base_rng.randint(w // 4, max(w // 4, 3 * w // 4))
    center_y = base_rng.randint(h // 4, max(h // 4, 3 * h // 4))

    objects = []

    kinds = [
        "tile",
        "glass",
        "hex",
        "stone",
        "puzzle",
        "shard",
        "glossy",
    ]

    if composition == "мозаика":
        kinds = ["tile", "glass", "hex", "stone", "shard"]

    elif composition == "пазлы":
        kinds = ["puzzle"]

    elif composition == "осколки":
        kinds = ["glass", "stone", "shard"]

    elif composition == "геометрия":
        kinds = ["hex", "tile", "shard"]

    # Каждый элемент выбирается независимо.
    for index in range(count):
        kind = base_rng.choice(kinds)

        if layout == "скопление":
            x = int(base_rng.gauss(center_x, w * 0.15))
            y = int(base_rng.gauss(center_y, h * 0.12))

        elif layout == "диагональ":
            t = base_rng.random()
            x = int(t * w + base_rng.randint(-base_size, base_size))
            y = int(t * h + base_rng.randint(-base_size, base_size))

        elif layout == "полоса":
            x = base_rng.randint(0, w)
            y = center_y + base_rng.randint(-base_size * 2, base_size * 2)

        elif layout == "угол":
            x = base_rng.randint(0, max(1, w // 3))
            y = base_rng.randint(0, max(1, h // 3))

            if base_rng.random() > 0.5:
                x = w - x

            if base_rng.random() > 0.5:
                y = h - y

        else:
            x = base_rng.randint(0, w)
            y = base_rng.randint(0, h)

        piece_w = base_rng.randint(
            max(18, int(base_size * 0.65)),
            max(25, int(base_size * 1.45))
        )

        piece_h = base_rng.randint(
            max(18, int(base_size * 0.65)),
            max(25, int(base_size * 1.45))
        )

        color = palette[base_rng.randrange(len(palette))]

        # Цветной или контурный элемент.
        # Вероятность меняется от композиции к композиции.
        outline_chance = base_rng.choice([
            0.0,
            0.2,
            0.35,
            0.5,
            0.7,
            1.0,
        ])

        outline_only = base_rng.random() < outline_chance

        # Случайные отдельные контурные элементы
        # среди цветных и наоборот.
        objects.append({
            "x": x,
            "y": y,
            "w": piece_w,
            "h": piece_h,
            "kind": kind,
            "color": color,
            "outline": outline_only,
            "seed": base_rng.randint(1, 999999999),
        })

    # Смешанная композиция может содержать
    # всего один элемент другого типа.
    if composition == "смешанная" and objects:
        special_count = base_rng.randint(
            1,
            min(5, len(objects))
        )

        special_kinds = [
            "puzzle",
            "glass",
            "hex",
            "stone",
            "shard",
            "tile",
        ]

        for i in range(special_count):
            obj = objects[base_rng.randrange(len(objects))]
            obj["kind"] = base_rng.choice(special_kinds)

    # Дополнительная случайность заполнения:
    # все цветные, все контурные или смешанные.
    fill_mode = base_rng.choice([
        "mixed",
        "mixed",
        "mixed",
        "all_color",
        "all_outline",
    ])

    if fill_mode == "all_color":
        for obj in objects:
            obj["outline"] = False

    elif fill_mode == "all_outline":
        for obj in objects:
            obj["outline"] = True

    # Фиксируем траектории и порядок.
    p = max(0.0, min(1.0, float(progress)))

    if not is_anim:
        p = 1.0

    assemble = min(1.0, p * 1.25)

    for index, obj in enumerate(objects):
        x = obj["x"]
        y = obj["y"]

        piece_w = obj["w"]
        piece_h = obj["h"]

        if is_anim:
            start_x = x + int(
                math.cos(index * 2.17) * w * 0.28
            )
            start_y = y + int(
                math.sin(index * 1.83) * h * 0.28
            )

            draw_x = int(
                start_x * (1 - assemble) + x * assemble
            )

            draw_y = int(
                start_y * (1 - assemble) + y * assemble
            )
        else:
            draw_x = x
            draw_y = y

        # Локальная генерация сохраняет форму
        # и внешний вид элемента между кадрами.
        piece_rng = random.Random(obj["seed"])

        _render_piece(
            canvas,
            draw_x - piece_w // 2,
            draw_y - piece_h // 2,
            (piece_w, piece_h),
            obj["kind"],
            obj["color"],
            obj["outline"],
            piece_rng,
        )

    return canvas
